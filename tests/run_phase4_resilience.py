"""NirapodNet Phase 4 resilience testing.

Run from the repository root with the project dependencies plus
the test dependencies installed:

    pip install -r requirements.txt -r requirements-test.txt
    python tests/run_phase4_resilience.py

It starts a real uvicorn server on a temporary database and
tests what happens when things break: a clean restart, the
admin backup and a restore from it, a SIGKILL in the middle
of a write burst, and clients that disconnect abruptly.

Honest scope note: NirapodNet is a single-server LAN app, so
there is no multi-node network partition to test — that item
means "a client disappearing mid-session must not break the
server for everyone else", and that is what is tested here.

It writes docs/RESILIENCE.md (human-readable) and
docs/RESILIENCE.json (machine-readable), and exits with code 0
only when every check passes.
"""

import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import httpx  # noqa: E402
from websockets.sync.client import connect as ws_connect  # noqa: E402

ADMIN_USERNAME = "bossadmin"
ADMIN_PASSWORD = "adminpass123"

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}: {name} {detail}")


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start_server(db_path, port, extra_env=None):
    env = dict(os.environ)
    env["NIRAPODNET_DB"] = "sqlite:///" + db_path
    env["NIRAPODNET_ADMIN_USERNAME"] = ADMIN_USERNAME
    env["NIRAPODNET_ADMIN_PASSWORD"] = ADMIN_PASSWORD
    env["NIRAPODNET_REGISTER_RATE_LIMIT"] = "10000"
    env["NIRAPODNET_WRITE_RATE_LIMIT"] = "10000"
    if extra_env:
        env.update(extra_env)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=REPO_ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base_url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with httpx.Client(trust_env=False, timeout=2) as c:
                if c.get(f"{base_url}/api").status_code == 200:
                    return proc, base_url
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("server did not come up")


def stop_server(proc, kill=False):
    if kill:
        proc.kill()
    else:
        proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def integrity_check(db_path):
    con = sqlite3.connect(db_path)
    try:
        rows = con.execute("PRAGMA integrity_check").fetchall()
        return rows == [("ok",)]
    finally:
        con.close()


def main():
    tmpdir = tempfile.mkdtemp(prefix="nirapodnet-resilience-")
    db_path = os.path.join(tmpdir, "test.db")
    port = free_port()
    report = {
        "date": datetime.now(timezone.utc).isoformat(),
        "scope": "single-server LAN app: restart, backup/restore, "
        "SIGKILL mid-burst, abrupt client disconnects. No "
        "multi-node partition exists to test.",
        "server": "uvicorn, single worker, localhost",
        "database": "SQLite (WAL), temporary file",
        "checks": {},
    }
    try:
        proc, base_url = start_server(db_path, port)
        print(f"server up on {base_url}")
        try:
            client = httpx.Client(
                base_url=base_url, timeout=30, trust_env=False
            )
            r = client.post(
                "/api/login",
                json={
                    "username": ADMIN_USERNAME,
                    "password": ADMIN_PASSWORD,
                },
            )
            assert r.status_code == 200, r.text
            admin_token = r.json()["token"]

            r = client.post(
                "/api/register",
                json={"username": "res-user", "password": "password123"},
            )
            assert r.status_code == 201, r.text
            r = client.post(
                "/api/login",
                json={"username": "res-user", "password": "password123"},
            )
            assert r.status_code == 200, r.text
            user_token = r.json()["token"]
            uh = auth(user_token)

            # Seed data that must survive a restart.
            r = client.post(
                "/messages",
                headers=uh,
                json={
                    "client_id": "res-1",
                    "sender_id": 999,
                    "content": "survive restart",
                },
            )
            assert r.status_code == 200, r.text
            r = client.post(
                "/api/checkins", headers=uh, json={"status": "SAFE"}
            )
            assert r.status_code == 201, r.text
            r = client.post(
                "/api/sos",
                headers=uh,
                json={
                    "emergency_type": "flood",
                    "latitude": 23.7,
                    "longitude": 90.4,
                    "description": "help",
                },
            )
            assert r.status_code == 201, r.text

            # ---------- 1. Clean restart keeps data ----------
            stop_server(proc)
            proc, base_url = start_server(db_path, free_port())
            client = httpx.Client(
                base_url=base_url, timeout=30, trust_env=False
            )
            r = client.post(
                "/api/login",
                json={"username": "res-user", "password": "password123"},
            )
            check(
                "login works after restart",
                r.status_code == 200,
                str(r.status_code),
            )
            user_token = r.json()["token"]
            uh = auth(user_token)
            r = client.get("/messages?limit=500", headers=uh)
            check(
                "message survives restart",
                r.status_code == 200
                and any(
                    m.get("client_id") == "res-1" for m in r.json()
                ),
            )
            r = client.get("/api/checkins/me", headers=uh)
            check(
                "check-in survives restart",
                r.status_code == 200
                and any(
                    c.get("status") == "SAFE" for c in r.json()
                ),
            )

            # ---------- 2. Backup and restore ----------
            r = client.post(
                "/api/login",
                json={
                    "username": ADMIN_USERNAME,
                    "password": ADMIN_PASSWORD,
                },
            )
            admin_token = r.json()["token"]
            r = client.get(
                "/api/admin/backup", headers=auth(admin_token)
            )
            check(
                "backup returns a SQLite file",
                r.status_code == 200
                and r.content[:16] == b"SQLite format 3\x00",
                f"{r.status_code} {len(r.content)} bytes",
            )
            backup_path = os.path.join(tmpdir, "backup.db")
            with open(backup_path, "wb") as f:
                f.write(r.content)
            check(
                "backup file passes integrity check",
                integrity_check(backup_path),
            )
            stop_server(proc)
            proc, base_url = start_server(backup_path, free_port())
            client = httpx.Client(
                base_url=base_url, timeout=30, trust_env=False
            )
            r = client.post(
                "/api/login",
                json={"username": "res-user", "password": "password123"},
            )
            check(
                "login works on the restored backup",
                r.status_code == 200,
                str(r.status_code),
            )
            r = client.get(
                "/messages?limit=500",
                headers=auth(r.json()["token"]),
            )
            check(
                "restored backup holds the message",
                r.status_code == 200
                and any(
                    m.get("client_id") == "res-1" for m in r.json()
                ),
            )

            # ---------- 3. SIGKILL mid-burst ----------
            stop_server(proc)
            proc, base_url = start_server(db_path, free_port())
            client = httpx.Client(
                base_url=base_url, timeout=30, trust_env=False
            )
            r = client.post(
                "/api/login",
                json={"username": "res-user", "password": "password123"},
            )
            assert r.status_code == 200, r.text
            burst_token = r.json()["token"]
            stop_flag = threading.Event()
            written = []

            def _burst():
                c = httpx.Client(
                    base_url=base_url, timeout=30, trust_env=False
                )
                i = 0
                while not stop_flag.is_set():
                    try:
                        r = c.post(
                            "/messages",
                            headers=auth(burst_token),
                            json={
                                "client_id": f"burst-{i}",
                                "sender_id": 999,
                                "content": "burst",
                            },
                        )
                        if r.status_code == 200:
                            written.append(f"burst-{i}")
                    except Exception:  # noqa: BLE001
                        pass
                    i += 1
                c.close()

            thread = threading.Thread(target=_burst, daemon=True)
            thread.start()
            time.sleep(2)
            stop_server(proc, kill=True)  # SIGKILL, no graceful shutdown
            stop_flag.set()
            thread.join(timeout=10)
            print(f"burst wrote {len(written)} messages before the kill")
            check(
                "database passes integrity check after SIGKILL",
                integrity_check(db_path),
            )
            proc, base_url = start_server(db_path, free_port())
            client = httpx.Client(
                base_url=base_url, timeout=30, trust_env=False
            )
            r = client.get("/api")
            check(
                "server comes back up after SIGKILL",
                r.status_code == 200,
                str(r.status_code),
            )
            r = client.post(
                "/api/login",
                json={"username": "res-user", "password": "password123"},
            )
            check(
                "login works after SIGKILL restart",
                r.status_code == 200,
                str(r.status_code),
            )

            # ---------- 4. Abrupt client disconnects ----------
            uh = auth(r.json()["token"])
            for i in range(10):
                r = client.post("/api/ws-ticket", headers=uh)
                assert r.status_code == 200, r.text
                ticket = r.json()["ticket"]
                port_now = base_url.rsplit(":", 1)[1]
                sock = ws_connect(
                    f"ws://127.0.0.1:{port_now}/ws?ticket={ticket}",
                    legacy=True,
                )
                sock.close()  # drop immediately, no message sent
            r = client.get("/api", headers=uh)
            check(
                "server healthy after 10 abrupt WS disconnects",
                r.status_code == 200,
                str(r.status_code),
            )
            r = client.post("/api/ws-ticket", headers=uh)
            assert r.status_code == 200, r.text
            ticket = r.json()["ticket"]
            port_now = base_url.rsplit(":", 1)[1]
            with ws_connect(
                f"ws://127.0.0.1:{port_now}/ws?ticket={ticket}",
                legacy=True,
            ) as ws:
                ws.send(
                    json.dumps(
                        {
                            "client_id": "res-ws-1",
                            "content": "still alive",
                            "seq": 1,
                            "ts": time.time(),
                        }
                    )
                )
                ack = json.loads(ws.recv())
            check(
                "new WS connection works after the disconnects",
                ack.get("type") == "ack",
                str(ack),
            )
        finally:
            stop_server(proc)

        # ---------- Reports ----------
        report["checks"] = {name: ok for name, ok in results}
        json_path = os.path.join(REPO_ROOT, "docs", "RESILIENCE.json")
        md_path = os.path.join(REPO_ROOT, "docs", "RESILIENCE.md")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(_render_markdown(report))
        print(f"wrote {md_path} and {json_path}")

        passed = sum(1 for _, ok in results if ok)
        print(f"=== {passed}/{len(results)} resilience checks passed ===")
        return 0 if passed == len(results) else 1
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _render_markdown(report):
    lines = [
        "# NirapodNet Resilience Testing (Phase 4)",
        "",
        f"Measured: {report['date']} (UTC).",
        "",
        "> **Scope:** single-server LAN app. Restart persistence,",
        "> backup/restore, SIGKILL during a write burst, and",
        "> abrupt client disconnects. There is no multi-node",
        "> network partition to test in this deployment.",
        "",
        "## Methodology",
        "",
        "`tests/run_phase4_resilience.py` starts a real uvicorn",
        "server on a temporary database: it seeds data, restarts",
        "the server on the same file, takes the admin backup and",
        "restores from it on a fresh server, kills the server",
        "with SIGKILL mid-burst and checks the database with",
        "`PRAGMA integrity_check`, then drops 10 WebSocket",
        "clients abruptly and verifies the server still serves",
        "new ones. Re-run with",
        "`python tests/run_phase4_resilience.py` — it regenerates",
        "this file and `docs/RESILIENCE.json`.",
        "",
        "## Results",
        "",
    ]
    for name, ok in report["checks"].items():
        lines.append(f"- {'PASS' if ok else 'FAIL'}: {name}")
    lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
