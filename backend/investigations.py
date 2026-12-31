from typing import Literal, Annotated
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, StringConstraints, model_validator
from backend.auth import DB, Actor, Engineer, Manager
from ai import agent, retrieval

router = APIRouter(tags=["Investigations"])
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class NewCase(BaseModel):
    title: Text
    sensor: Text


class Investigation(NewCase):
    id: int
    status: str
    created_at: datetime
    evidence: dict


class Cases(BaseModel):
    total: int
    items: list[Investigation]


class Changes(BaseModel):
    sections: dict[
        str, Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    ]
    revision: int = Field(ge=1)

    @model_validator(mode="after")
    def complete(self):
        if set(self.sections) != {f"D{i}" for i in range(1, 9)}:
            raise ValueError("All eight sections are required")
        return self


class Report(Changes):
    sources: list[str]


class Detail(Investigation):
    report: Report | None
    audit: list[dict]
    runs: list[dict]


class Decision(BaseModel):
    note: str = Field(default="", max_length=1000)


class Question(BaseModel):
    question: Text
    category: Literal["8D", "FMEA", "Containment"] | None = None


class Answer(BaseModel):
    answer: str
    sources: list[str]


def load(db, user, id, lock=False):
    query = "SELECT * FROM investigations WHERE id=%s" + (" FOR UPDATE" if lock else "")
    case = db.execute(query, (id,)).fetchone()
    if not case:
        raise HTTPException(404, "Investigation not found")
    if user.role != "manager" and user.id != case["owner_id"]:
        raise HTTPException(403, "Access denied")
    return case


def audit(db, id, user, action, note=""):
    db.execute(
        "INSERT INTO audit_log(investigation_id,user_id,action,note) VALUES (%s,%s,%s,%s)",
        (id, user.id, action, note),
    )


@router.post("/investigations", status_code=201)
def create(data: NewCase, db: DB, user: Engineer) -> Investigation:
    evidence = db.execute(
        """SELECT f.*,
            (SELECT json_agg(t ORDER BY t.rank) FROM
               (SELECT rank,sensor,score FROM feature_rankings ORDER BY rank LIMIT 3) t) AS leaders,
            (SELECT json_build_object('first',min(day),'last',max(day),
                         'lots',sum(total),'failed',sum(total-passed)) FROM daily_yield) AS scope
           FROM feature_rankings f WHERE f.sensor=%s""",
        (data.sensor,),
    ).fetchone()
    if not evidence:
        raise HTTPException(422, "Choose a ranked sensor")
    case = db.execute(
        """INSERT INTO investigations(owner_id,title,sensor,evidence,status)
           VALUES (%s,%s,%s,%s,'Draft') RETURNING *""",
        (user.id, data.title, data.sensor, Jsonb(evidence)),
    ).fetchone()
    audit(db, case["id"], user, "Opened")
    return Investigation(**case)


@router.get("/investigations")
def cases(
    db: DB,
    user: Actor,
    q: str = "",
    status: str = "",
    page: int = Query(1, ge=1),
    size: int = Query(12, ge=1, le=100),
) -> Cases:
    sql = """ FROM investigations WHERE (%s OR owner_id=%s) AND (%s='' OR status=%s)
           AND (title ILIKE %s OR sensor ILIKE %s) """
    params = (user.role == "manager", user.id, status, status, "%" + q + "%", "%" + q + "%")
    total = db.execute("SELECT count(*) n" + sql, params).fetchone()["n"]
    rows = db.execute(
        "SELECT *" + sql + " ORDER BY id DESC LIMIT %s OFFSET %s",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return Cases(total=total, items=rows)


@router.get("/investigations/{id}")
def detail(id: int, db: DB, user: Actor) -> Detail:
    case = load(db, user, id)
    report = db.execute("SELECT * FROM reports WHERE id=%s", (id,)).fetchone()
    history = db.execute(
        """SELECT username,action,note,created_at FROM audit_log JOIN users ON user_id=users.id
                    WHERE investigation_id=%s ORDER BY audit_log.id""",
        (id,),
    ).fetchall()
    runs = db.execute(
        "SELECT * FROM agent_runs WHERE investigation_id=%s ORDER BY id DESC", (id,)
    ).fetchall()
    return Detail(**case, report=report, audit=history, runs=runs)


@router.post("/reports/{inv_id}/draft")
def generate(inv_id: int, db: DB, user: Engineer) -> Report:
    case = load(db, user, inv_id, True)
    if (
        case["status"] != "Draft"
        or db.execute("SELECT 1 FROM reports WHERE id=%s", (inv_id,)).fetchone()
    ):
        raise HTTPException(409, "This report cannot be generated again")
    trace = []
    failed = False
    try:
        with db.transaction():
            recommendation = agent.draft(db, case, trace)
    except Exception as exc:
        failed = True
        recommendation = "Draft failed. Check Ollama and the model configuration."
        trace.append({"error": type(exc).__name__})
    db.execute(
        "INSERT INTO agent_runs(investigation_id,trace,recommendation) VALUES (%s,%s,%s)",
        (inv_id, Jsonb(trace), recommendation),
    )
    if failed:
        db.commit()
        raise HTTPException(503, recommendation)
    audit(db, inv_id, user, "Draft generated")
    return Report(**db.execute("SELECT * FROM reports WHERE id=%s", (inv_id,)).fetchone())


@router.put("/reports/{id}")
def edit(id: int, data: Changes, db: DB, user: Engineer) -> Report:
    case = load(db, user, id, True)
    if case["status"] not in ("Draft", "Rejected"):
        raise HTTPException(409, "Report is locked")
    row = db.execute(
        "UPDATE reports SET sections=%s,revision=revision+1 WHERE id=%s AND revision=%s RETURNING *",
        (Jsonb(data.sections), id, data.revision),
    ).fetchone()
    if not row:
        raise HTTPException(409, "Refresh the report before editing")
    db.execute("UPDATE investigations SET status='Draft' WHERE id=%s", (id,))
    audit(db, id, user, "Draft saved")
    return Report(**row)


def transition(db, user, id, expected, target, action, note=""):
    case = load(db, user, id, True)
    if (
        case["status"] != expected
        or not db.execute("SELECT 1 FROM reports WHERE id=%s", (id,)).fetchone()
    ):
        raise HTTPException(409, "Report is missing or no longer in the expected state")
    db.execute("UPDATE investigations SET status=%s WHERE id=%s", (target, id))
    audit(db, id, user, action, note)
    return Investigation(**load(db, user, id))


@router.post("/reports/{id}/submit")
def submit(id: int, db: DB, user: Engineer) -> Investigation:
    return transition(db, user, id, "Draft", "Pending", "Submitted")


@router.post("/reports/{id}/approve")
def approve(id: int, db: DB, user: Manager, data: Decision = Decision()) -> Investigation:
    return transition(db, user, id, "Pending", "Closed", "Approved", data.note)


@router.post("/reports/{id}/reject")
def reject(id: int, db: DB, user: Manager, data: Decision) -> Investigation:
    if not data.note.strip():
        raise HTTPException(422, "Explain which changes are required")
    return transition(db, user, id, "Pending", "Rejected", "Rejected", data.note)


@router.post("/chat")
def chat(data: Question, db: DB, user: Actor) -> Answer:
    try:
        return Answer(**retrieval.answer(db, data.question, data.category))
    except Exception:
        raise HTTPException(503, "Retrieval failed. Check the local Ollama models.")
