"""NirapodNet Phase 4 measurements (latency, throughput, load, delivery).

Run from the repository root with the project dependencies plus
the test dependencies installed:

    pip install -r requirements.txt -r requirements-test.txt
    python tests/run_phase4_measurements.py

The script starts a real uvicorn server on a temporary SQLite
database (it never touches a real nirapodnet.db), measures the
running app over real HTTP and WebSocket, writes the report to
docs/BENCHMARKS.md (human-readable) and docs/BENCHMARKS.json
(machine-readable), then stops the server. It exits with code 0
only when every measurement passes its threshold.

What is measured:
  1. REST latency — POST /messages and GET /api/broadcasts,
     100 requests each: mean / p50 / p95 / max.
  2. Broadcast propagation — 5 WebSocket clients, one operator
     broadcast, time from the POST until each client receives it.
  3. Throughput — concurrent POST /messages for 5 seconds.
  4. Load — 10, 20 and 50 concurrent users, each doing login +
     check-in + message + broadcast list: success rate and p95.
  5. Delivery reliability — 20 messages sent, then counted back
     through GET /messages.

Latency numbers are reported, not asserted, except for a generous
sanity cap (p95 under 2 seconds on localhost). Success and
delivery rates ARE asserted: load success >= 95%, delivery 20/20.
"""

import json
import os
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import partial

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


def stats_ms(latencies):
    ordered = sorted(latencies)
    n = len(ordered)
    return {
        "n": n,
        "mean_ms": round(statistics.mean(ordered), 2),
        "p50_ms": round(ordered[int(0.50 * (n - 1))], 2),
        "p95_ms": round(ordered[int(0.95 * (n - 1))], 2),
        "max_ms": round(ordered[-1], 2),
    }


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def wait_for_server(base_url, timeout=30):
    # trust_env=False: this VM sets proxy variables whose NO_PROXY
    # list contains bracketed IPv6 entries ([::1]) that httpx
    # 0.29.0 cannot parse. The server is on localhost, so no
    # proxy is wanted anyway.
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with httpx.Client(trust_env=False, timeout=2) as c:
                r = c.get(f"{base_url}/api")
            if r.status_code == 200:
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    return False


def _register(client, username):
    r = client.post(
        "/api/register",
        json={"username": username, "password": "password123"},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _login(client, username):
    r = client.post(
        "/api/login",
        json={"username": username, "password": "password123"},
    )
    assert r.status_code == 200, r.text
    return r.json()["token"]


def register_and_login(client, username):
    uid = _register(client, username)
    return uid, _login(client, username)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def main():
    tmpdir = tempfile.mkdtemp(prefix="nirapodnet-measure-")
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    report = {
        "date": datetime.now(timezone.utc).isoformat(),
        "server": "uvicorn, single worker, localhost",
        "database": "SQLite (WAL), temporary file",
        "python": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "measurements": {},
    }

    env = dict(os.environ)
    env["NIRAPODNET_DB"] = "sqlite:///" + os.path.join(tmpdir, "test.db")
    env["NIRAPODNET_ADMIN_USERNAME"] = ADMIN_USERNAME
    env["NIRAPODNET_ADMIN_PASSWORD"] = ADMIN_PASSWORD
    # Raise the per-IP register limit and the per-user write limit
    # so the measurement itself never trips them.
    env["NIRAPODNET_REGISTER_RATE_LIMIT"] = "10000"
    env["NIRAPODNET_WRITE_RATE_LIMIT"] = "10000"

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
    try:
        if not wait_for_server(base_url):
            print("FAIL: server did not come up")
            return 1
        print(f"server up on {base_url}")

        client = httpx.Client(base_url=base_url, timeout=30, trust_env=False)
        admin_token = None
        r = client.post(
            "/api/login",
            json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
        )
        assert r.status_code == 200, r.text
        admin_token = r.json()["token"]

        # A role change invalidates all sessions (Phase 3), so
        # promote BEFORE logging in — a token from before the
        # promotion is dead.
        operator_id = _register(client, "measure-operator")
        r = client.patch(
            f"/api/admin/users/{operator_id}/role",
            headers=auth(admin_token),
            json={"role": "operator"},
        )
        assert r.status_code == 200, r.text
        operator_token = _login(client, "measure-operator")

        # --- 1. REST latency -------------------------------------
        _, user_token = register_and_login(client, "measure-latency")
        headers = auth(user_token)
        lat_post, lat_get = [], []
        for i in range(100):
            t0 = time.perf_counter()
            r = client.post(
                "/messages",
                headers=headers,
                json={
                    "client_id": f"lat-{i}",
                    "sender_id": 999,
                    "content": "latency probe",
                },
            )
            lat_post.append((time.perf_counter() - t0) * 1000)
            assert r.status_code == 200, r.text
        for _ in range(100):
            t0 = time.perf_counter()
            r = client.get("/api/broadcasts", headers=headers)
            lat_get.append((time.perf_counter() - t0) * 1000)
            assert r.status_code == 200, r.text
        rest = {
            "post_message": stats_ms(lat_post),
            "list_broadcasts": stats_ms(lat_get),
        }
        report["measurements"]["rest_latency"] = rest
        print("REST latency:", json.dumps(rest))
        check(
            "REST latency p95 under 2s",
            rest["post_message"]["p95_ms"] < 2000
            and rest["list_broadcasts"]["p95_ms"] < 2000,
        )

        # --- 2. Broadcast propagation ----------------------------
        ws_users = []
        for i in range(5):
            _, token = register_and_login(client, f"measure-ws-{i}")
            r = client.post("/api/ws-ticket", headers=auth(token))
            assert r.status_code == 200, r.text
            ws_users.append(r.json()["ticket"])
        sockets = [
            ws_connect(
                f"ws://127.0.0.1:{port}/ws?ticket={ticket}", legacy=True
            )
            for ticket in ws_users
        ]
        try:
            t0 = time.perf_counter()
            r = client.post(
                "/api/broadcasts",
                headers=auth(operator_token),
                json={
                    "type": "Load Test",
                    "message": "propagation probe",
                    "priority": "critical",
                },
            )
            assert r.status_code == 201, r.text
            bid = r.json()["id"]

            def _recv(sock):
                deadline = time.time() + 10
                while time.time() < deadline:
                    try:
                        msg = json.loads(sock.recv(timeout=2))
                    except Exception:  # noqa: BLE001
                        continue
                    if msg.get("type") == "broadcast" and msg.get("id") == bid:
                        return (time.perf_counter() - t0) * 1000
                return None

            with ThreadPoolExecutor(max_workers=5) as pool:
                prop = list(pool.map(_recv, sockets))
        finally:
            for sock in sockets:
                try:
                    sock.close()
                except Exception:  # noqa: BLE001
                    pass
        prop_ok = all(v is not None for v in prop)
        prop_stats = stats_ms(prop) if prop_ok else {"n": 0}
        report["measurements"]["broadcast_propagation_ms"] = prop_stats
        print("broadcast propagation (ms):", prop)
        check("broadcast reaches all 5 WS clients", prop_ok)

        # --- 3. Throughput ---------------------------------------
        def _post_burst(seed):
            c = httpx.Client(base_url=base_url, timeout=30, trust_env=False)
            _, token = register_and_login(c, f"measure-tp-{seed}")
            count = 0
            deadline = time.time() + 5
            i = 0
            while time.time() < deadline:
                r = c.post(
                    "/messages",
                    headers=auth(token),
                    json={
                        "client_id": f"tp-{seed}-{i}",
                        "sender_id": 999,
                        "content": "throughput probe",
                    },
                )
                if r.status_code == 200:
                    count += 1
                i += 1
            c.close()
            return count

        with ThreadPoolExecutor(max_workers=10) as pool:
            counts = list(pool.map(_post_burst, range(10)))
        total = sum(counts)
        throughput = {"requests": total, "seconds": 5, "req_per_sec": total / 5}
        report["measurements"]["throughput"] = throughput
        print("throughput:", throughput)
        check("throughput at least 20 req/s", total / 5 >= 20)

        # --- 4. Load: 10 / 20 / 50 concurrent users --------------
        load = {}

        def _one_user(level, i):
            c = httpx.Client(base_url=base_url, timeout=30, trust_env=False)
            lat = []
            ok = True
            fail = ""
            try:
                # Usernames must be unique across load levels: the
                # levels run on the same server one after another,
                # so measure-load-0 in the 10-user level and in the
                # 20-user level would otherwise collide (409).
                _, token = register_and_login(c, f"measure-load-{level}-{i}")
                h = auth(token)
                for step, method, path, payload in [
                    ("checkin", "POST", "/api/checkins", {"status": "SAFE"}),
                    (
                        "message",
                        "POST",
                        "/messages",
                        {
                            "client_id": f"load-{level}-{i}",
                            "sender_id": 999,
                            "content": "load probe",
                        },
                    ),
                    ("list", "GET", "/api/broadcasts", None),
                ]:
                    t0 = time.perf_counter()
                    if method == "POST":
                        r = c.post(path, headers=h, json=payload)
                    else:
                        r = c.get(path, headers=h)
                    lat.append((time.perf_counter() - t0) * 1000)
                    if r.status_code not in (200, 201):
                        ok = False
                        fail = f"{step}:{r.status_code}"
                        break
            except Exception as exc:  # noqa: BLE001
                ok = False
                # The assert message is the response body, so a
                # failed register/login shows up here verbatim.
                fail = f"exc:{type(exc).__name__}:{str(exc)[:100]}"
            finally:
                c.close()
            return ok, lat, fail

        for n in (10, 20, 50):
            with ThreadPoolExecutor(max_workers=n) as pool:
                outcomes = list(
                    pool.map(partial(_one_user, n), range(n))
                )
            ok_count = sum(1 for ok, _, _ in outcomes if ok)
            all_lat = [v for _, lat, _ in outcomes for v in lat]
            fail_counts = {}
            for _, _, fail in outcomes:
                if fail:
                    fail_counts[fail] = fail_counts.get(fail, 0) + 1
            level = {
                "users": n,
                "success": f"{ok_count}/{n}",
                "success_rate": round(ok_count / n, 3),
                "p95_ms": stats_ms(all_lat)["p95_ms"] if all_lat else None,
                "failures": fail_counts,
            }
            load[str(n)] = level
            print(f"load {n}:", level)
            check(f"load {n} users success >= 95%", ok_count / n >= 0.95)
        report["measurements"]["load"] = load

        # --- 5. Delivery reliability ------------------------------
        _, d_token = register_and_login(client, "measure-delivery")
        sent = [f"del-{i}" for i in range(20)]
        for cid in sent:
            r = client.post(
                "/messages",
                headers=auth(d_token),
                json={
                    "client_id": cid,
                    "sender_id": 999,
                    "content": "delivery probe",
                },
            )
            assert r.status_code == 200, r.text
        # The list is capped at 500 per page and the earlier
        # sections already created hundreds of messages, so page
        # through until all 20 are found or the pages run out.
        seen = set()
        offset = 0
        while len(seen & set(sent)) < len(sent):
            r = client.get(
                f"/messages?limit=500&offset={offset}",
                headers=auth(d_token),
            )
            assert r.status_code == 200, r.text
            page = r.json()
            if not page:
                break
            seen |= {m["client_id"] for m in page}
            if len(page) < 500:
                break
            offset += 500
        delivered = sum(1 for cid in sent if cid in seen)
        delivery = {"sent": 20, "delivered": delivered}
        report["measurements"]["delivery_reliability"] = delivery
        print("delivery:", delivery)
        check("delivery 20/20", delivered == 20)

        # --- Reports ------------------------------------------------
        report_path = os.path.join(REPO_ROOT, "docs", "BENCHMARKS.md")
        json_path = os.path.join(REPO_ROOT, "docs", "BENCHMARKS.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        md = _render_markdown(report)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"wrote {report_path} and {json_path}")

        passed = sum(1 for _, ok in results if ok)
        print(f"=== {passed}/{len(results)} measurement checks passed ===")
        return 0 if passed == len(results) else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmpdir, ignore_errors=True)


def _render_markdown(report):
    m = report["measurements"]
    lines = [
        "# NirapodNet Benchmarks (Phase 4)",
        "",
        f"Measured: {report['date']} (UTC).",
        "",
        "## Environment",
        "",
        f"- Server: {report['server']}",
        f"- Database: {report['database']}",
        f"- Python: {report['python']}",
        f"- CPUs available: {report['cpu_count']}",
        "",
        "## Methodology",
        "",
        "All numbers come from `tests/run_phase4_measurements.py`,",
        "which starts a real uvicorn server on a temporary database",
        "and measures it over real HTTP and WebSocket. Latency is",
        "measured on localhost, so it shows the server cost, not",
        "network cost. Success and delivery rates are asserted;",
        "latency numbers are reported (sanity cap: p95 under 2 s).",
        "Re-run with `python tests/run_phase4_measurements.py` —",
        "it regenerates this file and `docs/BENCHMARKS.json`.",
        "",
        "## Results",
        "",
        "### REST latency (100 requests each)",
        "",
        "| Endpoint | n | mean (ms) | p50 (ms) | p95 (ms) | max (ms) |",
        "|---|---|---|---|---|---|",
    ]
    for name, s in m["rest_latency"].items():
        lines.append(
            f"| {name} | {s['n']} | {s['mean_ms']} | {s['p50_ms']} | "
            f"{s['p95_ms']} | {s['max_ms']} |"
        )
    prop = m["broadcast_propagation_ms"]
    lines += [
        "",
        "### Broadcast propagation (5 WebSocket clients)",
        "",
        f"- n: {prop.get('n', 0)}, mean: {prop.get('mean_ms', '-')} ms, "
        f"p50: {prop.get('p50_ms', '-')} ms, "
        f"p95: {prop.get('p95_ms', '-')} ms, "
        f"max: {prop.get('max_ms', '-')} ms",
        "",
        "### Throughput (10 threads, 5 seconds, POST /messages)",
        "",
        f"- {m['throughput']['requests']} requests in "
        f"{m['throughput']['seconds']} s = "
        f"{m['throughput']['req_per_sec']:.1f} req/s",
        "",
        "### Load (login + check-in + message + broadcast list per user)",
        "",
        "| Users | Success | p95 (ms) |",
        "|---|---|---|",
    ]
    for n, level in m["load"].items():
        lines.append(
            f"| {n} | {level['success']} | {level['p95_ms']} |"
        )
    lines += [
        "",
        "### Delivery reliability",
        "",
        f"- Sent {m['delivery_reliability']['sent']} messages, "
        f"counted back {m['delivery_reliability']['delivered']} "
        "through GET /messages.",
        "",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
