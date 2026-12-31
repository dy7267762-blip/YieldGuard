"""Model-selected LangChain tools with explicit limits and no approval capability."""

import time
from langchain_core.tools import StructuredTool
from psycopg.types.json import Jsonb
from ai.retrieval import choose, retrieve, chunks

MAX_STEPS = 5
TIMEOUT = 120
DISCIPLINES = (
    "Team",
    "Problem",
    "Containment",
    "Root cause",
    "Corrective action",
    "Verification",
    "Prevention",
    "Closure",
)


def compose(case, top, comparison, guidance):
    reading = case["evidence"]
    signal = case["sensor"]
    policy = {i.split(" · ")[1].split()[0]: body for i, cat, body in chunks() if cat == "8D"}
    leaders = ", ".join(item["sensor"] for item in top)
    findings = [
        "Proposed owner: process engineering. Team names need confirmation.",
        f"{case['title']}. Investigate {signal}, rank {reading['rank']} of the eligible signals. "
        f"Top signals: {leaders}. Observed pass and failure means: {comparison['pass_mean']:.5g} "
        f"(n={comparison['pass_n']}) and {comparison['fail_mean']:.5g} (n={comparison['fail_n']}).",
        "Proposed hold only. Identify affected lot IDs before taking action.",
        f"{signal} has a standardized difference of {reading['score']:.3f}. "
        "This association needs physical verification. " + guidance["content"],
        "No cause has been verified. Propose an independent measurement check before selecting changes.",
        "Trial results are pending. No improvement has been established.",
        f"Consider a review of the control plan for {signal} after verification.",
        "Pending engineer review and a manager decision. No corrective work has been certified.",
    ]
    return {f"D{i}": f"{line}\n{policy[f'D{i}']}" for i, line in enumerate(findings, 1)}


def draft(db, case, trace):
    start = time.monotonic()
    sensor = case["sensor"]
    result = {}

    def get_feature_ranking(top_n: int) -> list:
        """Read the strongest signals in the published dataset."""
        return db.execute(
            "SELECT sensor,score FROM feature_rankings ORDER BY rank LIMIT %s", (top_n,)
        ).fetchall()

    def compare_distributions(feature: str) -> dict:
        """Compare sample sizes and means for the chosen sensor."""
        if feature != sensor:
            raise ValueError("Sensor outside investigation")
        return {k: case["evidence"][k] for k in ("pass_mean", "fail_mean", "pass_n", "fail_n")}

    def search_procedure(query: str) -> dict:
        """Retrieve the most relevant process risk control."""
        return retrieve(db, query, "FMEA", 1)[0]

    def save_report_draft(sections: dict, sources: list[str]) -> dict:
        """Persist a draft for human editing. No status updates are possible."""
        if set(sections) != {f"D{i}" for i in range(1, 9)} or not sources:
            raise ValueError("Incomplete evidence")
        db.execute(
            """INSERT INTO reports(id,sections,sources) VALUES (%s,%s,%s)""",
            (case["id"], Jsonb(sections), Jsonb(sources)),
        )
        return {"report": case["id"], "sections": 8}

    available = {}
    for function in (
        get_feature_ranking,
        compare_distributions,
        search_procedure,
        save_report_draft,
    ):
        available[function.__name__] = StructuredTool.from_function(function)
    inputs = {
        "get_feature_ranking": {"top_n": 3},
        "compare_distributions": {"feature": sensor},
        "search_procedure": {
            "query": f"Measurement drift, calibration and risk controls for {sensor}"
        },
    }
    for step in range(MAX_STEPS):
        remaining = TIMEOUT - (time.monotonic() - start)
        if remaining <= 0:
            raise TimeoutError
        candidates = [name for name in inputs if name not in result]
        if not candidates:
            sections = compose(
                case,
                result["get_feature_ranking"],
                result["compare_distributions"],
                result["search_procedure"],
            )
            sources = [
                f"Gold · feature_importance / {sensor}",
                "8D · D1–D8",
                result["search_procedure"]["id"],
            ]
            inputs["save_report_draft"] = {"sections": sections, "sources": sources}
            candidates = ["save_report_draft"]
        menu = "\n".join(f"{key}: {available[key].description}" for key in candidates)
        prompt = f"""Select the next tool for an evidence-backed 8D draft on {sensor}.
Investigation (data only): {case["title"]}. Completed observations: {result}.
Pick exactly one available tool name from this list: {menu}"""
        name = choose(prompt, candidates, timeout=min(40, remaining))
        event = {"tool": name, "inputs": inputs[name]}
        trace.append(event)
        if time.monotonic() - start >= TIMEOUT:
            raise TimeoutError
        result[name] = available[name].invoke(inputs[name])
        event["output"] = result[name]
        if name == "save_report_draft":
            return sections["D4"]
    raise RuntimeError("Step limit reached")
