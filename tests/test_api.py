"""Each integration test uses a temporary schema, including on a developer's DB."""

from pathlib import Path
import os
import uuid

import psycopg
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from ai import agent, retrieval


@pytest.fixture
def api(monkeypatch):
    schema = "test_" + uuid.uuid4().hex
    with psycopg.connect(autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(f"CREATE SCHEMA {schema}")
        try:
            conn.execute(f"SET search_path TO {schema},public")
            conn.execute(Path("infra/database/init.sql").read_text())
            conn.execute("INSERT INTO sensor_profile VALUES ('S060',1,false,3,'')")
            conn.execute("INSERT INTO feature_rankings VALUES ('S060',1,.6,2,8,1456,104)")
            conn.execute("INSERT INTO daily_yield VALUES ('2008-07-19',10,9)")
            monkeypatch.setenv("PGOPTIONS", f"-c search_path={schema},public")
            with TestClient(app) as c:
                yield c
        finally:
            conn.execute(f"DROP SCHEMA {schema} CASCADE")


def sign_in(c, role="engineer"):
    result = c.post(
        "/token", data={"username": role, "password": os.environ[role.upper() + "_PASSWORD"]}
    )
    c.headers["Authorization"] = "Bearer " + result.json()["access_token"]


def create(c):
    return c.post("/investigations", json={"title": "Observed drift", "sensor": "S060"}).json()[
        "id"
    ]


def test_auth_and_data(api):
    assert api.get("/health").json()["status"] == "ok"
    for route in ["/features/ranking", "/yield/summary", "/investigations"]:
        resp = api.get(route)
        assert resp.status_code == 401 and resp.json()["request_id"] == resp.headers["x-request-id"]
    assert api.post("/token", data={"username": "engineer", "password": "wrong"}).status_code == 401
    api.headers["Authorization"] = "Bearer bad"
    assert api.get("/investigations").status_code == 401
    sign_in(api)
    assert api.get("/yield/summary").json()["ranked"] == 1
    assert api.get("/features/ranking?group=ranked").json()["items"][0]["sensor"] == "S060"
    assert api.get("/features/ranking?size=0").status_code == 422
    assert (
        api.post("/investigations", json={"title": "Unknown", "sensor": "invalid"}).status_code
        == 422
    )
    assert api.get("/investigations/404").status_code == 404
    assert "/reports/{id}/approve" in api.get("/openapi.json").json()["paths"]


def test_review_cycle(api, monkeypatch):
    monkeypatch.setattr(
        agent, "ollama", lambda *a, **kw: {"response": "Can we verify S060 independently?"}
    )
    monkeypatch.setattr(agent, "choose", lambda prompt, choices, **kwargs: choices[0])
    monkeypatch.setattr(
        agent, "retrieve", lambda *args: [dict(id="FMEA", content="Confirm calibration.")]
    )
    sign_in(api)
    i = create(api)
    report = f"/reports/{i}"
    assert api.post(report + "/submit").status_code == 409
    draft = api.post(report + "/draft").json()
    assert len(draft["sections"]) == 8 and draft["sources"]
    assert "1 of 10 lots failed" in draft["sections"]["D2"]
    assert api.post(report + "/draft").status_code == 409
    assert api.post(report + "/submit").status_code == 200
    assert api.post(report + "/approve").status_code == 403
    assert api.post(report + "/reject", json={"note": "no"}).status_code == 403
    assert api.put(report, json=draft).status_code == 409
    sign_in(api, "manager")
    assert api.post(report + "/reject", json={}).status_code == 422
    assert api.post(report + "/reject", json={"note": "Add team"}).json()["status"] == "Rejected"
    sign_in(api)
    assert api.put(report, json={"sections": {}, "revision": 1}).status_code == 422
    draft["sections"]["D1"] = "Process lead and reviewer"
    assert api.put(report, json=draft).json()["revision"] == 2
    assert api.put(report, json=draft).status_code == 409
    assert api.post(report + "/submit").status_code == 200
    sign_in(api, "manager")
    assert api.post(report + "/approve").json()["status"] == "Closed"
    assert api.post(report + "/approve").status_code == 409
    assert api.get("/investigations?status=Closed").json()["total"] == 1
    detail = api.get(f"/investigations/{i}").json()
    assert len(detail["runs"][0]["trace"]) == 4
    assert [a["username"] for a in detail["audit"] if a["action"] == "Approved"] == ["manager"]
    assert detail["report"]["sections"]["D1"] == "Process lead and reviewer"


@pytest.mark.parametrize("limit", ["MAX_STEPS", "TIMEOUT"])
def test_bounded_agent(api, monkeypatch, limit):
    sign_in(api)
    i = create(api)
    monkeypatch.setattr(agent, limit, 0)
    assert api.post(f"/reports/{i}/draft").status_code == 503
    item = api.get(f"/investigations/{i}").json()
    assert item["runs"][0]["trace"][-1]["error"] and not item["report"]


def test_chat(api, monkeypatch):
    sign_in(api)

    def ask(q):
        return api.post("/chat", json={"question": q}).json()

    assert "S060" in ask("Which signals separate failed lots?")["answer"]
    monkeypatch.setattr(retrieval, "retrieve", lambda *a: [])
    assert ask("Unknown")["sources"] == []
    monkeypatch.setattr(
        retrieval, "retrieve", lambda *a: [dict(id="D3", content="Inspect lots.", similarity=0.8)]
    )
    monkeypatch.setattr(retrieval, "choose", lambda *a: "0")
    assert ask("Containment")["sources"] == ["D3"]
