"""Exercise retrieval and the complete answer path against the running database."""

import json
from backend.auth import connect
from ai.retrieval import answer, retrieve, DECLINE

QUESTIONS = [
    ("Who leads the 8D team in D1?", "D1", "process engineer"),
    ("What must the D2 problem description include?", "D2", "lot count"),
    ("What belongs in D3 containment?", "D3", "isolate"),
    ("How should we investigate root cause in D4?", "D4", "hypothesis"),
    ("How do we select a corrective action in D5?", "D5", "controlled trial"),
    ("How to verify corrective action?", "D6", "post-trial"),
    ("How does D7 prevent recurrence?", "D7", "control plan"),
    ("Who approves closure in D8?", "D8", "quality manager"),
    ("What is a failure mode in process FMEA?", "Failure modes", "process step"),
    ("What do severity, occurrence and detection mean?", "Risk review", "frequency"),
    ("What can missing sensor readings indicate?", "Missing readings", "logging gap"),
    ("Which signals separate failed lots?", "Gold", "S060"),
    ("What is the weather tomorrow?", None, None),
    ("Who is the chief executive?", None, None),
    ("What is the price of gold today?", None, None),
]


def evaluate(db):
    results = []
    for question, expected, key in QUESTIONS:
        if expected == "Gold":
            ids = [
                "Gold · " + r["sensor"]
                for r in db.execute("SELECT sensor FROM feature_rankings ORDER BY rank LIMIT 3")
            ]
        else:
            ids = [d["id"] for d in retrieve(db, question)]
        reply = answer(db, question)
        hit = any(expected in x for x in ids) if expected else None
        correct = (
            (key in reply["answer"] and any(expected in x for x in reply["sources"]))
            if expected
            else (reply["answer"] == DECLINE and not reply["sources"])
        )
        results.append(
            dict(
                question=question,
                expected=expected,
                key=key,
                retrieved=ids,
                hit=hit,
                correct=correct,
                **reply,
            )
        )
    return dict(
        hit_rate=sum(bool(r["hit"]) for r in results) / sum(r["hit"] is not None for r in results),
        correctness=sum(r["correct"] for r in results) / len(results),
        declined=sum(r["correct"] and not r["expected"] for r in results),
        results=results,
    )


if __name__ == "__main__":
    with connect() as db:
        print(json.dumps(evaluate(db), indent=2, ensure_ascii=False))
