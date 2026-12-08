# NirapodNet Resilience Testing (Phase 4)

Measured: 2026-11-29T17:30:28.847055+00:00 (UTC).

> **Scope:** single-server LAN app. Restart persistence,
> backup/restore, SIGKILL during a write burst, and
> abrupt client disconnects. There is no multi-node
> network partition to test in this deployment.

## Methodology

`tests/run_phase4_resilience.py` starts a real uvicorn
server on a temporary database: it seeds data, restarts
the server on the same file, takes the admin backup and
restores from it on a fresh server, kills the server
with SIGKILL mid-burst and checks the database with
`PRAGMA integrity_check`, then drops 10 WebSocket
clients abruptly and verifies the server still serves
new ones. Re-run with
`python tests/run_phase4_resilience.py` — it regenerates
this file and `docs/RESILIENCE.json`.

## Results

- PASS: login works after restart
- PASS: message survives restart
- PASS: check-in survives restart
- PASS: backup returns a SQLite file
- PASS: backup file passes integrity check
- PASS: login works on the restored backup
- PASS: restored backup holds the message
- PASS: database passes integrity check after SIGKILL
- PASS: server comes back up after SIGKILL
- PASS: login works after SIGKILL restart
- PASS: server healthy after 10 abrupt WS disconnects
- PASS: new WS connection works after the disconnects

