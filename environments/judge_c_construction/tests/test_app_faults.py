"""Fault schedule tests: seeded 429s and 500s, the no-3-in-a-row rule and one stale read."""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from judge_c_construction.app import db
from judge_c_construction.app.faults import FaultConfig, FaultSchedule, coerce, load_config
from judge_c_construction.app.main import create_app
from judge_c_construction.generator.canary import CANARY


def cfg(**kw):
    base = {"seed": 11, "rate": 0.3, "kinds": [429, 500], "retry_after_s": 2, "stale_reads": 0}
    base.update(kw)
    return FaultConfig(**base)


def draws(config, n):
    sched = FaultSchedule(config)
    return [sched.next() for _ in range(n)]


@pytest.fixture
def make_client(tmp_path):
    def build(config):
        path = tmp_path / "judge_c.db"
        db.init_db(path)
        con = sqlite3.connect(path)
        con.execute(
            "INSERT INTO submittal_log (id, project_id, number, status) VALUES (1, 1, 'S-001', 'open')"
        )
        con.commit()
        con.close()
        app = create_app(db_path=path, log_path=tmp_path / "api_log.jsonl", page_size_cap=10, faults=config)
        return TestClient(app), path

    return build


def test_same_seed_same_schedule():
    assert draws(cfg(), 200) == draws(cfg(), 200)
    assert draws(cfg(), 200) != draws(cfg(seed=12), 200)


def test_rate_zero_and_no_config_give_no_faults():
    assert all(d is None for d in draws(cfg(rate=0.0), 500))
    assert load_config(None) is None


def test_load_config_from_file(tmp_path, monkeypatch):
    p = tmp_path / "faults.json"
    p.write_text(json.dumps({"seed": 3, "rate": 0.2, "kinds": [429], "retry_after_s": 1, "stale_reads": 1}))
    monkeypatch.setenv("JUDGE_C_FAULTS", str(p))
    loaded = load_config()
    assert loaded == FaultConfig(seed=3, rate=0.2, kinds=[429], retry_after_s=1, stale_reads=1)


FILE_FIELDS = {"seed": 3, "rate": 0.2, "kinds": [429], "retry_after_s": 1, "stale_reads": 1}


def test_canary_key_loads_like_the_same_file_without_it(tmp_path):
    with_canary = {"_canary": CANARY, **FILE_FIELDS}
    path_with = tmp_path / "with.json"
    path_without = tmp_path / "without.json"
    path_with.write_text(json.dumps(with_canary))
    path_without.write_text(json.dumps(FILE_FIELDS))
    assert load_config(str(path_with)) == load_config(str(path_without))
    assert load_config(str(path_with)) == FaultConfig(**FILE_FIELDS)
    assert coerce(with_canary) == coerce(dict(FILE_FIELDS))


def test_unknown_key_still_raises(tmp_path):
    bogus = {**FILE_FIELDS, "bogus": 1}
    path = tmp_path / "bogus.json"
    path.write_text(json.dumps(bogus))
    with pytest.raises(TypeError):
        load_config(str(path))
    with pytest.raises(TypeError):
        coerce(bogus)


def test_never_three_faults_in_a_row():
    seq = draws(cfg(rate=0.95), 1000)
    for i in range(len(seq) - 2):
        assert not (seq[i] and seq[i + 1] and seq[i + 2]), i


def test_fault_rate_in_bounds_over_1000_draws():
    seq = draws(cfg(rate=0.2), 1000)
    hits = sum(1 for d in seq if d)
    assert 140 <= hits <= 260
    assert {d for d in seq if d} == {429, 500}


def test_429_carries_retry_after(make_client):
    client, _ = make_client(cfg(rate=0.5, kinds=[429], retry_after_s=3))
    statuses = []
    for _ in range(40):
        r = client.get("/submittals")
        statuses.append(r.status_code)
        if r.status_code == 429:
            assert r.headers["Retry-After"] == "3"
    assert 429 in statuses and 200 in statuses


def test_faulted_post_writes_nothing(make_client):
    config = cfg(rate=0.5, kinds=[500])
    expected = draws(config, 60)
    client, path = make_client(config)
    for i, planned in enumerate(expected):
        r = client.post("/notes", json={"to_party": "owner", "subject": f"n{i}", "body": "b", "cites": []})
        assert r.status_code == (500 if planned else 201)
    con = sqlite3.connect(path)
    try:
        written = [r[0] for r in con.execute("SELECT subject FROM notes ORDER BY id")]
    finally:
        con.close()
    assert written == [f"n{i}" for i, planned in enumerate(expected) if not planned]


def test_exactly_one_stale_read(make_client):
    client, _ = make_client(cfg(rate=0.0, stale_reads=1))
    before = client.get("/submittals").json()
    assert before["version"] == 0
    post = client.post("/submittals/1/action", json={"action": "reject", "reason_code": "param_mismatch", "cites": []})
    assert post.json()["version"] == 1
    stale = client.get("/submittals").json()
    assert stale["version"] == 0
    assert stale["items"][0]["status"] == "open"
    fresh = [client.get("/submittals").json() for _ in range(5)]
    assert all(b["version"] == 1 and b["items"][0]["status"] == "rejected" for b in fresh)


def test_no_stale_read_when_off(make_client):
    client, _ = make_client(cfg(rate=0.0, stale_reads=0))
    client.post("/submittals/1/action", json={"action": "reject", "reason_code": "param_mismatch", "cites": []})
    assert client.get("/submittals").json()["version"] == 1


def test_health_never_faults(make_client):
    client, _ = make_client(cfg(rate=0.95))
    for _ in range(100):
        assert client.get("/health").status_code == 200


def test_faults_are_logged(make_client, tmp_path):
    client, _ = make_client(cfg(rate=0.5, kinds=[500]))
    for _ in range(20):
        client.get("/rfis")
    lines = [json.loads(x) for x in (tmp_path / "api_log.jsonl").read_text().splitlines()]
    assert len(lines) == 20
    assert any(x["fault"] == 500 and x["status"] == 500 for x in lines)
    assert [x["n"] for x in lines] == list(range(20))
