# NirapodNet Benchmarks (Phase 4)

Measured: 2026-11-29T17:29:09.937151+00:00 (UTC).

## Environment

- Server: uvicorn, single worker, localhost
- Database: SQLite (WAL), temporary file
- Python: 3.12.3
- CPUs available: 4

## Methodology

All numbers come from `tests/run_phase4_measurements.py`,
which starts a real uvicorn server on a temporary database
and measures it over real HTTP and WebSocket. Latency is
measured on localhost, so it shows the server cost, not
network cost. Success and delivery rates are asserted;
latency numbers are reported (sanity cap: p95 under 2 s).
Re-run with `python tests/run_phase4_measurements.py` —
it regenerates this file and `docs/BENCHMARKS.json`.

## Results

### REST latency (100 requests each)

| Endpoint | n | mean (ms) | p50 (ms) | p95 (ms) | max (ms) |
|---|---|---|---|---|---|
| post_message | 100 | 7.86 | 7.03 | 10.55 | 26.07 |
| list_broadcasts | 100 | 4.73 | 4.34 | 5.77 | 17.19 |

### Broadcast propagation (5 WebSocket clients)

- n: 5, mean: 15.17 ms, p50: 15.12 ms, p95: 15.4 ms, max: 15.43 ms

### Throughput (10 threads, 5 seconds, POST /messages)

- 405 requests in 5 s = 81.0 req/s

### Load (login + check-in + message + broadcast list per user)

| Users | Success | p95 (ms) |
|---|---|---|
| 10 | 10/10 | 209.02 |
| 20 | 20/20 | 1102.55 |
| 50 | 50/50 | 7868.5 |

### Delivery reliability

- Sent 20 messages, counted back 20 through GET /messages.

