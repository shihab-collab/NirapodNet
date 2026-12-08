"""Smoke tests proving the Phase 4 pytest framework works.

These mirror the core Phase 2 flows, in pytest form. The older
run_*_checks.py suites stay untouched; this file is the seed of
the measurement framework — latency, throughput and load tests
build on the same fixtures.
"""

import time

from conftest import auth


def test_api_online(client):
    r = client.get("/api")
    assert r.status_code == 200


def test_homepage_loads(client):
    r = client.get("/")
    assert r.status_code == 200


def test_register_and_login(user):
    assert user["id"] is not None
    assert user["token"]


def test_plain_user_cannot_broadcast(client, user):
    r = client.post(
        "/api/broadcasts",
        headers=auth(user["token"]),
        json={
            "type": "Flood Warning",
            "message": "Move to shelter",
            "priority": "critical",
        },
    )
    assert r.status_code == 403


def test_operator_broadcast_and_verify(client, operator):
    r = client.post(
        "/api/broadcasts",
        headers=auth(operator["token"]),
        json={
            "type": "Flood Warning",
            "message": "Move to shelter",
            "priority": "critical",
        },
    )
    assert r.status_code == 201
    bid = r.json()["id"]
    r = client.get(
        f"/api/broadcasts/{bid}/verify",
        headers=auth(operator["token"]),
    )
    assert r.status_code == 200
    assert r.json()["valid"] is True


def test_broadcast_invalid_priority(client, operator):
    r = client.post(
        "/api/broadcasts",
        headers=auth(operator["token"]),
        json={"type": "T", "message": "m", "priority": "urgent"},
    )
    assert r.status_code == 422


def test_checkin_flow(client, user):
    r = client.post(
        "/api/checkins",
        headers=auth(user["token"]),
        json={"status": "SAFE"},
    )
    assert r.status_code == 201
    r = client.get("/api/checkins/me", headers=auth(user["token"]))
    assert r.status_code == 200
    assert any(c["status"] == "SAFE" for c in r.json())


def test_sos_flow(client, user, operator):
    r = client.post(
        "/api/sos",
        headers=auth(user["token"]),
        json={
            "emergency_type": "flood",
            "latitude": 23.7,
            "longitude": 90.4,
            "description": "help",
        },
    )
    assert r.status_code == 201
    # Listing SOS needs a responder-or-above role; a plain user gets 403.
    r = client.get("/api/sos", headers=auth(user["token"]))
    assert r.status_code == 403
    r = client.get("/api/sos", headers=auth(operator["token"]))
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_pagination_cap(client, user):
    for i in range(3):
        r = client.post(
            "/messages",
            headers=auth(user["token"]),
            json={
                "client_id": f"smoke-{i}",
                "sender_id": 999,
                "content": "hello",
            },
        )
        assert r.status_code == 200
    r = client.get("/messages?limit=9999", headers=auth(user["token"]))
    assert r.status_code == 422
    r = client.get("/messages?limit=2", headers=auth(user["token"]))
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_ws_ticket_flow(client, user):
    r = client.post("/api/ws-ticket", headers=auth(user["token"]))
    assert r.status_code == 200
    ticket = r.json()["ticket"]
    assert ticket and ticket != user["token"]
    with client.websocket_connect(f"/ws?ticket={ticket}") as ws:
        ws.send_json(
            {
                "client_id": "smoke-ws-1",
                "content": "ticket hello",
                "seq": 1,
                "ts": time.time(),
            }
        )
        ack = ws.receive_json()
    assert ack.get("type") == "ack"
