# NirapodNet — Progress Log

## Overview
This document serves as a chronological work history and project diary for NirapodNet. Each entry records the date, phase, tasks completed, decisions made, blockers encountered, and next steps.

---

## 2026-08-17 — Project Initialization

**Phase:** 0 — Foundation  
**Status:** In Progress

### Tasks Completed
- [x] Created project repository structure
- [x] Created README.md with project overview, architecture, and quick start
- [x] Copied MASTER_PLAN.md to docs/MASTER_PLAN.md (complete project specification)
- [x] Created ROADMAP.md with 14 phases and detailed task breakdowns
- [x] Created PROGRESS.md (this file)
- [x] Created .gitignore for Python, Node, IDE, and environment files
- [x] Created LICENSE (MIT License)

### Decisions Made
- Project structure follows the recommended repository layout
- Documentation organized in docs/ directory
- MIT License chosen for open-source portfolio project
- Roadmap structured around 14 phases matching MASTER_PLAN.md

### Blockers
- None at this stage

### Next Steps
- Initialize Git repository
- Set up Python virtual environment
- Create initial project structure (backend/, frontend/, docker-compose.yml)
- Begin Phase 1: Core Prototype implementation

---

## 2026-10-20 — Phase 2 Completion

**Phase:** 2 — Emergency System
**Status:** Completed

### Tasks Completed
- [x] Emergency Broadcast completed: `POST /api/broadcasts` for operators/admins, live WebSocket delivery to all connected users, and the frontend's missing `syncMissedBroadcasts()` implemented so missed broadcasts are fetched with `after_id` after a reconnect
- [x] Safety Check-In completed: `POST /api/checkins` with the four statuses (SAFE, NEED_HELP, NOT_AT_LOCATION, UNABLE_TO_RESPOND), optional link to a broadcast, per-user history (`GET /api/checkins/me`), operator list and an aggregation summary that counts only each user's latest check-in
- [x] Operator/admin dashboard UI added to the existing page: SOS incident list with status-advance buttons, broadcast composer, check-in summary, and audit log view (operator/admin only)
- [x] Audit logging added for critical actions: role changes, SOS creation, SOS status changes, broadcast creation, and check-ins (`GET /api/audit-logs`, operator/admin only)
- [x] First-admin bootstrap added: `NIRAPODNET_ADMIN_USERNAME` / `NIRAPODNET_ADMIN_PASSWORD` environment variables create or promote the first admin at startup; without them startup behaviour is unchanged
- [x] Frontend login flow fixed to use the Phase 2 auth system (`/api/register` + `/api/login` with a password field); the old flow called `/users` with only a username and could no longer log in
- [x] Check-in panel added to the frontend with the four status buttons
- [x] `pwdlib[argon2]` pinned to `==0.3.1` in requirements.txt (it was the only unpinned dependency)
- [x] Phase 2 test log written: `tests/phase-2-test-log.md`

### Decisions Made
- Broadcast priority levels stay as implemented and used by the frontend/CSS: info, warning, critical
- The broadcast WebSocket payload uses `type: "broadcast"` for routing and `broadcast_type` for the broadcast's own type, matching the existing frontend handler
- Audit logging is a new table only; no existing table was altered, so databases created by earlier phases upgrade automatically on startup (verified in the test log)
- Geographic targeting for broadcasts is deferred to Phase 6 (Geospatial Layer): user areas/locations do not exist before that phase, and phases proceed serially. In Phase 2 a broadcast targets the whole local network. The ROADMAP checkbox stays open until Phase 6
- Phase 1 behaviour was preserved and all Phase 1 tests were re-run as regression tests and pass. (Correction, added at the hard check below: Phase 1 *code* was not literally untouched — the frontend login flow, template and CSS changed where Phase 2 authentication required it.)

### Blockers
- None

### Metrics
- 36/36 automated checks passed (authentication, RBAC, broadcast, SOS, check-in, audit, WebSocket, Phase 1 regression)
- Existing-database upgrade test passed (old data preserved, new table auto-created)
- Real uvicorn run passed

### Next Steps
- Phase 3 — Security, in serial order (nothing from Phase 3 was started in this phase)

---

## 2026-10-20 — Phase 2 Hard Check

**Phase:** 2 — Emergency System
**Status:** Completed (verified)

An independent static audit plus a separate adversarial test run
(37 checks) were performed against the completion claim above.
The audit corroborated the core claim (broadcast, check-in, SOS
lifecycle, RBAC enforcement, password hashing, audit-log
existence), and the adversarial run initially failed 5 checks.
All of the following were found and fixed the same day:

- The roadmap's "Responder" role could not be assigned at all
  (400). `responder` is now accepted everywhere the `rescue` tier
  is, and existing `rescue` accounts are unaffected
- SOS latitude/longitude accepted any value (e.g. 999). Range
  validation added (-90..90, -180..180; out-of-range returns 422)
- The roadmap's broadcast priority levels (Critical, High,
  Medium, Low) were not accepted (422). They are now implemented
  end to end; info/warning remain as legacy aliases
- The WebSocket path ignored the REST message limits: a
  5000-character message and a 300-character client_id were
  stored. The WebSocket handler now enforces the same
  1-2000 / 1-100 limits and replies with an error frame
- The SOS form hardcoded type "other", null coordinates and a
  fixed description. The form now has a type selector, a
  description field, and best-effort browser geolocation
- `syncMissedBroadcasts()` silently dropped all but the newest
  missed broadcast. Every missed broadcast is now also added to
  the message list as a system notice
- A check-in could stay silently linked to a broadcast banner
  that had been acknowledged or hidden. The link is now cleared
  on acknowledge and only used while the banner is visible
- The dashboard had no admin functions and no session handling.
  It now includes admin user/role management, a recent check-in
  list, SOS history, a logout button, and session restore via
  `GET /api/me`
- The admin bootstrap wrote no audit entry. It now records an
  `admin_bootstrapped` audit event (create and promote)
- The completion evidence lived outside the repo. The automated
  suite is now committed as `tests/run_phase2_checks.py`
  (44/44 passing) and the protocol is documented in
  `docs/API.md`

Re-verification after the fixes: committed suite 44/44, the
original Phase 2 suite 36/36, the adversarial suite 37/37, the
existing-database upgrade test, and a real uvicorn run all pass.

Remaining known items, deliberately not hidden: audit entries
are written in a second commit after the action (not one
transaction); Phase 1's Docker Compose checkbox stays open;
broadcast geographic targeting stays deferred to Phase 6.

---

## Template for Future Entries

### YYYY-MM-DD — Descriptive Title

**Phase:** X — Phase Name  
**Status:** Not Started / In Progress / Completed / Blocked

### Tasks Completed
- [ ] Task description
- [ ] Task description

### Decisions Made
- Key architectural or technical decisions
- Tool/technology selections
- Scope changes

### Blockers
- Description of blocker
- Impact assessment
- Mitigation plan

### Metrics (if applicable)
- Performance measurements
- Test results
- User feedback scores

### Next Steps
- Immediate next tasks
- Upcoming milestones

---

## 2026-10-30 — Phase 3 Started (Security, in progress)

**Phase:** 3 — Security
**Status:** In Progress (not Completed — see open items below)

Continuity: before any Phase 3 code, the local clone was
aligned to the GitHub head `4a07639` (Phase 2 push). The
working tree was verified byte-for-byte identical to
`origin/main` (hashes matched, 3 untracked files identical)
before `git reset --hard origin/main`, so no Phase 2 work
was lost and the tree is now clean at `4a07639`.

### Tasks Completed
- [x] Security headers middleware on every response (CSP, nosniff, DENY framing, Referrer-Policy, Permissions-Policy; HSTS only over HTTPS)
- [x] Session tokens stored hashed (SHA-256), 24-hour expiry kept, 5-session cap per user, role change invalidates all of that user's sessions
- [x] Rate limiting (in-memory, per process): login 10/minute per IP + username (env-tunable), authenticated writes 120/minute per user, WebSocket 30 messages per 10 seconds per connection; 429 with Retry-After
- [x] Replay protection: optional Idempotency-Key header on POST /messages, /api/sos, /api/broadcasts, /api/checkins; WebSocket optional seq (strictly increasing per connection) and ts (within 5 minutes); frontend now sends seq + ts
- [x] Broadcast signing: HMAC-SHA256 over id|issued_by|type|message|priority|created_at, signature in API and WebSocket payloads, GET /api/broadcasts/{id}/verify endpoint
- [x] Input validation and sanitization: control-character rejection and whitespace stripping for usernames, message content, broadcast fields and SOS descriptions (frontend already renders with textContent)
- [x] Threat modeling and security architecture documented in docs/SECURITY.md, with an OWASP Top 10 self-review
- [x] Old-database upgrade: broadcasts table gains a signature column via migration on startup (create_all alone does not add columns); verified with a pre-Phase-3 database
- [x] Automated suite tests/run_phase3_checks.py: 34/34 passed; Phase 2 suite still 44/44; real uvicorn run passed with headers visible

### Decisions Made
- No new third-party dependency in Phase 3 (stdlib HMAC only). HMAC signing is server-side tamper evidence, not public-key verification — documented honestly in docs/SECURITY.md, not claimed as otherwise.
- End-to-end encryption is NOT implemented and NOT claimed: messages are encrypted in transit only under TLS and stored in clear text. A per-user E2E design for group LAN chat is deferred, because it would change the offline-first UX and needs its own key-management design.
- WSS is deployment-dependent: the frontend already uses wss: over HTTPS, and TLS is documented with a uvicorn command, but no certificate is bundled or checked in.
- Signing key: NIRAPODNET_SIGNING_KEY from the environment is the production path; without it the server uses an ephemeral per-process key and old signatures stop verifying after a restart.
- WebSocket token still travels as a query parameter for compatibility; documented as a residual risk, header-based WS auth is a follow-up.

### Blockers
- One real bug found by testing and fixed the same day: the session cap deleted the newest session instead of the oldest (slice direction). Fixed in app/crud.py; Phase 3 suite then passed 34/34.
- One real upgrade bug found by testing and fixed the same day: pre-Phase-3 databases failed broadcast queries (missing signature column). Fixed with a startup migration in app/main.py; old broadcast lists and verifies as signature_present=False, valid=False.

### Metrics
- Phase 3 suite: 34/34 passed
- Phase 2 regression suite: 44/44 passed (unchanged)
- Old-database upgrade test: passed
- Real uvicorn run: passed

### Next Steps
- End-to-end encryption design (deferred, see above)
- Public-key broadcast signing to complement or replace HMAC
- Header-based WebSocket authentication
- Audit logging for failed logins and rate-limit hits
- Removing inline style attributes so CSP can drop 'unsafe-inline'
- Formal penetration test (Phase 4 item)
- Only after those decisions: mark Phase 3 Completed and push, with the user's permission (no commit/push in this session)

---
## 2026-11-25 — Phase 3 completion work (Path A, TLS limit accepted)

**Phase:** 3 — Security  
**Status:** Completed 2026-11-26 — pushed as commit a0acb24, CI green (Tests run #1, success), LAN WSS test passed 2026-11-25

**Decision (2026-11-25, user chose Path A):** end-to-end encryption is NOT built in Phase 3. The TLS-only limit is accepted and documented as an accepted limitation in docs/SECURITY.md, README.md, PROGRESS.md and ROADMAP.md. If E2E is ever needed, it is a new phase of work. Public-key broadcast signing is likewise deferred — HMAC stays, because the server is the only signer.

### Tasks Completed
- [x] E2E accepted limit documented (Path A): docs/SECURITY.md "Accepted limitations" section and follow-ups list, README.md honesty line, PROGRESS.md and ROADMAP.md decision notes
- [x] Failed-login and rate-limit audit logging: `login_failed` and `login_rate_limited` for known accounts in `POST /api/login`; `rate_limit_hit` for authenticated writes (`_check_write_rate_limit` now takes db, limit env-tunable via `NIRAPODNET_WRITE_RATE_LIMIT`, default 120). Attempts for unknown usernames cannot be attributed to an account (actor_id is a foreign key), so they are rate-limited but not audit-logged — documented in docs/SECURITY.md
- [x] CSP 'unsafe-inline' removed: template uses a `.hidden` class in style.css instead of `style="display:none"` attributes (7 removed, 0 remain); the one visibility read in app.js now uses `getComputedStyle`; CSP style-src is 'self' only
- [x] docs/API.md updated: GET/DELETE /api/sessions, POST /api/ws-ticket, GET /api/admin/backup, pagination (limit/offset, cap 500) on all list endpoints, register rate limit, failed-login/rate-limit audit logging, E2E accepted limit; WebSocket section rewritten for the ticket flow and per-message session re-check
- [x] docs/SECURITY.md updated: audit-fixes section for commit 91cb13a (WS ticket, pagination, WAL/backup, session revoke, atomic audit, register limit, real root SECURITY.md), Path A decision, HMAC-kept decision, WS ticket residual risk, logging section
- [x] CI workflow `.github/workflows/tests.yml`: Python 3.12, syntax checks, all four suites (Phase 2, Phase 3, audit fixes, Phase 3 completion), plus a Docker image build on every push/PR to main
- [x] Dockerfile (python:3.12-slim, uvicorn on port 8000, TLS and database via environment/volume, secrets never baked in) and .dockerignore. Not verified locally: this machine has no Docker, so docker build was never run here. The CI workflow builds the image, so the first push to main is what verifies it — do not claim the Dockerfile works until CI passes.
- [x] Router split: app/main.py 1,624 lines → 110 lines; routes moved verbatim to app/routers/ (core, auth, users, messages, sos, broadcasts, checkins, admin, websocket), shared helpers to app/helpers.py (including broadcast_sos/broadcast_alert, which two routers share). Two split bugs found by the test gate and fixed: a local `from .security import` inside the WebSocket handler, and a missing UserSession import in helpers. Backup of the pre-split app/main.py kept at `~/workspace/projects/NirapodNet-main.py.91cb13a.bak`
- [x] New suite tests/run_phase3_completion_checks.py: 18/18 passed (login_failed, login_rate_limited, rate_limit_hit, CSP header, no style= attributes, docs checks)

### Decisions Made
- Phase 3 marked Completed 2026-11-26: the LAN WSS test passed (2026-11-25) and CI went green on the pushed commit a0acb24 (Tests run #1, success, 2026-11-26). The Dockerfile build is now verified by CI, not just claimed.
- Router split is a mechanical move, not a behaviour change: handler code is verbatim, only `@app.*` became `@router.*`. The four suites are the gate.

### Metrics
- Phase 2 suite: 44/44 passed (after the router split)
- Phase 3 suite: 34/34 passed (after the router split)
- Audit fixes suite: 40/40 passed (after the router split)
- Phase 3 completion suite: 18/18 passed
- Old-database upgrade test: passed (broadcasts table without signature column re-gains it via the startup migration; new broadcast verifies valid: true)
- Real uvicorn run: passed (/api online, CSP without 'unsafe-inline', served page has 0 style= attributes, login works, plain-HTTP warning printed)
- py_compile OK, node --check app/static/app.js OK, AI-sign grep clean

### Next Steps
- LAN WSS test by the user — done 2026-11-25, passed (see the 2026-11-25 WSS test entry below)
- Push this work to GitHub — done 2026-11-26, commit a0acb24 (pushed by the user from VS Code; the GitHub App route returned 403)
- CI green 2026-11-26 (Tests run #1, success) — Phase 3 marked Completed in ROADMAP.md and PROGRESS.md
- Formal penetration test remains a Phase 4 item

---
## 2026-11-25 — LAN WSS test passed (user's PC)

**Phase:** 3 — Security (WSS item)  
**Status:** Passed — verified on the user's PC over the LAN

The user regenerated the self-signed certificate with the
correct LAN IP (first attempt used 192.168.1.10, the real
IP is 192.168.1.19) and restarted the server with TLS.
`git status` confirmed cert.pem and key.pem are
untracked; they are now also ignored in .gitignore so
they can never be committed by accident.

Server log evidence (same WiFi):
- 192.168.1.2 (second device) opened
  `https://192.168.1.19:8000`, registered (201), logged
  in (200), got a WS ticket (200) and connected:
  `WebSocket /ws?ticket=... [accepted]`, connection open
- SOS created (201), check-ins created (201), SOS
  status advanced (PATCH ... 200), broadcasts created
  (201) from both 192.168.1.19 and 192.168.1.2
- The page was served over HTTPS, so the WebSocket ran
  over wss: (the frontend chooses wss: on HTTPS)

Recorded in docs/SECURITY.md ("Running over TLS (WSS)")
and in ROADMAP.md (WSS checkbox ticked with the test
note). Phase 3 was marked Completed 2026-11-26: pushed
as a0acb24, CI green (Tests run #1, success).

---

## 2026-11-29 — Phase 4 Started (Measurement)

**Phase:** 4 — Measurement
**Status:** In Progress

**Continuity:** before any Phase 4 code, the local clone was
synced to the remote head `e8794b9` (docs follow-up commit,
"Docs: mark Phase 3 Completed after push a0acb24 and green
CI") and verified clean — Phase 3 work is fully on GitHub
and CI is green. The follow-up commit only changed
PROGRESS.md; the ROADMAP.md CI-note fix from the cleanup
was not placed by the user, so it is re-applied here.

**Scope (from ROADMAP.md, unchanged):** performance
baselines and reliability metrics — pytest framework,
latency measurement, throughput, packet loss / delivery
reliability, load tests (10 / 20 / 50 concurrent users),
penetration testing, resilience testing, test
methodology docs, CI/CD with automated tests, benchmark
reports. Target: Week 11-12.

**Notes:**
- The CI/CD item is largely done already: the Phase 3
  workflow (`.github/workflows/tests.yml`) runs all four
  suites plus a Docker build on every push/PR, and it went
  green on a0acb24. Phase 4 extends it to run pytest too.
- Penetration testing here means an automated
  self-assessment against the running app (auth bypass,
  IDOR, rate-limit, header and input checks), not a formal
  external penetration test — that needs an external
  tester and is out of scope for this phase.
- The existing `tests/run_*_checks.py` suites stay as
  they are; pytest is added alongside them for the new
  measurement work, not as a rewrite of the old suites.

---

## 2026-11-29 — Phase 4 foundation: pytest framework (10/10)

**Phase:** 4 — Measurement, first item
**Status:** framework built and verified locally; not yet pushed

**New files:**
- `pytest.ini` — `testpaths = tests`, `python_files = test_*.py`
  (the old `run_*_checks.py` suites are not collected by pytest).
- `requirements-test.txt` — pytest 9.2.0, httpx 0.29.0,
  websockets 17.4 (the versions verified locally).
- `tests/conftest.py` — one temp SQLite database per pytest
  session (same pattern as the run_* suites), session TestClient,
  `user` / `operator` / `admin` fixtures with unique usernames,
  register rate limit raised for the suite.
- `tests/test_smoke.py` — 10 smoke tests mirroring the core
  Phase 2 flows (API online, register/login, broadcast 403 for
  plain user, operator broadcast + signature verify, invalid
  priority 422, check-in flow, SOS flow, pagination cap,
  WS ticket flow).

**Changed:**
- `.github/workflows/tests.yml` — installs
  `requirements-test.txt` and runs `python -m pytest tests/ -q`
  before the Docker build step.

**Verification (fresh venv, 2026-11-29):**
- pytest: **10 passed** (one fix during the run: GET /api/sos
  needs responder-or-above, plain user gets 403 — the test now
  asserts that too).
- Regression, all still green: Phase 2 **44/44**, Phase 3
  **34/34**, audit **40/40**, completion **18/18**.
- `py_compile` OK. Docker build is verified by CI on push,
  not locally.

**Next in Phase 4:** latency measurement (end-to-end +
broadcast propagation), throughput, load tests (10 / 20 / 50
concurrent users), automated penetration self-assessment,
resilience tests, methodology docs, benchmark reports.

---

## 2026-11-29 — Phase 4 measurements: latency, throughput, load, delivery (7/7)

**Phase:** 4 — Measurement
**Status:** measurements built and verified locally; not yet pushed

**New files:**
- `tests/run_phase4_measurements.py` — starts a real uvicorn
  server on a temp database, measures over real HTTP + WebSocket,
  writes `docs/BENCHMARKS.md` + `docs/BENCHMARKS.json`, exits 0
  only if all 7 checks pass.
- `docs/BENCHMARKS.md`, `docs/BENCHMARKS.json` — first baseline
  (generated by the script on 2026-11-29).

**Changed:**
- `.github/workflows/tests.yml` — new "Phase 4 measurements"
  step after the pytest step.

**Results (localhost, single uvicorn worker, SQLite WAL):**
- REST latency (100 req each): POST /messages mean 8.9 ms,
  p95 14.7 ms; GET /api/broadcasts mean 5.1 ms, p95 6.9 ms.
- Broadcast propagation: ~15 ms to all 5 WebSocket clients.
- Throughput: 111 req/s (10 threads, POST /messages, 5 s).
- Load (login + check-in + message + list per user): 10/10,
  20/20, 50/50 success — but p95 grows steeply: 294 ms →
  1,410 ms → 5,789 ms. Success is 100% at every level; the
  slowdown at 50 users is most likely argon2 login cost plus
  single-worker SQLite write contention, not dropped requests.
  Recorded honestly here; no threshold was set on load p95.
- Delivery reliability: 20/20 messages counted back.

**Three bugs found while building (all in the script, not the app):**
- httpx 0.29.0 cannot parse this VM's proxy variables
  (NO_PROXY holds bracketed IPv6 like `[::1]`) — the script
  now uses `trust_env=False` on every httpx client.
- A role change invalidates all sessions (Phase 3 rule) — the
  operator must be promoted BEFORE login, not after.
- Load usernames collided across levels (`measure-load-0`
  reused in the 10/20/50 runs → 409 "Username already
  exists") — usernames are now level-scoped
  (`measure-load-{level}-{i}`). The server was right to
  reject the duplicates.
- The delivery check first read only the first 500 messages
  and missed the newest 20 — it now pages with offset until
  all are found or the pages run out.

**Verification (fresh venv, 2026-11-29):** measurements **7/7**;
pytest **10/10**; Phase 2 **44/44**, Phase 3 **34/34**, audit
**40/40**, completion **18/18**; `py_compile` OK.

**Still open in Phase 4:** penetration self-assessment,
resilience testing (network partition, node failure).

---

## 2026-11-29 — Phase 4 penetration self-assessment (37/37)

**Phase:** 4 — Measurement
**Status:** built and verified locally; not yet pushed

**New files:**
- `tests/run_phase4_pentest.py` — automated self-assessment
  against a real uvicorn server on a temp database.
- `docs/PENTEST.md`, `docs/PENTEST.json` — report (methodology
  + all 37 results).

**Changed:**
- `.github/workflows/tests.yml` — new "Phase 4 penetration
  self-assessment" step.

**Scope (honest):** automated self-assessment, NOT a formal
external penetration test — that needs an independent tester.
A pass means the control held against these probes.

**Coverage (37 checks):** unauthenticated access (401),
wrong-role access (403, incl. operator vs admin backup),
session revoke (other sessions die, current lives),
tampered/random tokens (401), cross-user data isolation
(check-ins, SOS status/history), control characters (422),
SQL injection strings (401, no bypass), 200 KB message (422,
no 500), login brute force (10x401 then 429), register limit
(3x201 then 429, on a second server with limit 3), security
headers (CSP without unsafe-inline, nosniff, DENY,
no-referrer), WS ticket (valid acks, reuse rejected, garbage
rejected), broadcast signature verify (valid true, missing
404), idempotent replay (same message id), static traversal
(404, plain and encoded).

**Two bugs found while building (both in the script, not the app):**
- The session-revoke test killed the script's own user token
  too — it now logs in again for the later sections.
- The SQL injection probes first used a 1-char password, so
  the 422 came from password validation, not the payload —
  probes now use a valid-length password and return 401.
- The websockets sync client has send/recv, not
  send_json/receive_json (those are TestClient's).

**Verification (fresh venv, 2026-11-29):** pentest **37/37**.

## 2026-11-29 — Phase 4 resilience testing (12/12)

**Phase:** 4 — Measurement
**Status:** built and verified locally; not yet pushed

**New files:**
- `tests/run_phase4_resilience.py` — restart, backup/restore,
  SIGKILL mid-burst, abrupt disconnects, on a real server.
- `docs/RESILIENCE.md`, `docs/RESILIENCE.json` — report.

**Changed:**
- `.github/workflows/tests.yml` — new "Phase 4 resilience
  tests" step.
- `ROADMAP.md` — the last two Phase 4 checkboxes ticked
  (penetration testing, resilience testing). All 10 Phase 4
  items are now done; Phase 4 itself is NOT marked Completed
  yet — that happens after the push and a green CI run.

**Results (12 checks):** login/message/check-in survive a
clean restart; admin backup returns a valid SQLite file
(188,416 bytes) that passes integrity check and restores
with its data; 246 messages written before a SIGKILL, then
`PRAGMA integrity_check` = ok and the server comes back up
with login working; 10 abrupt WS disconnects leave the
server healthy and a new WS connection acks.

**Scope note:** single-server LAN app — there is no
multi-node network partition to test; the tested meaning is
"a client disappearing mid-session must not break the server
for everyone else".

**Verification (fresh venv, 2026-11-29):** resilience **12/12**.

---

## 2026-12-08 — Phase 5 Started (First Real Pilot)

**Deployment package (Phase 5 item 1) — done locally.**
`Dockerfile` gained a `HEALTHCHECK` (standard-library only:
`GET /api` must answer; interval 30s, timeout 5s,
start-period 10s, retries 3), so `docker compose ps` now
shows `(healthy)` when the app is up. New guide
`docs/DEPLOYMENT.md` covers the whole pilot deployment:
prerequisites, `.env` (signing key via
`openssl rand -hex 32`, admin credentials before first
start), self-signed TLS certificate generation for the LAN
IP, start commands (plain and TLS), the verify steps
(second-device broadcast / SOS / check-in), update
procedure, backup/restore via the admin endpoint, a
pilot-day checklist, troubleshooting, and the known limits
(single server, TLS-only, root in container, self-signed
cert warning).

**Verification:** the exact healthcheck command was tested
against a real uvicorn server — exit 0 while the server was
up, non-zero after it stopped. Docker itself was not
available on this machine, so the image build is verified by
CI on push (same as Phase 3). The temporary venv was lost
with a VM replacement and recreated
(`/tmp/nn-phase4-venv`, pytest 9.2.0).

**Still open:** Phase 4 push has NOT happened — remote head
is still `e8794b9` (checked 2026-12-08). The 13 Phase 4
files plus these Phase 5 files are all uncommitted in the
local clone, waiting for the user's VS Code push. Phase 4
stays In Progress until that push lands and CI is green.
The rest of Phase 5 (training materials, pilot deployment,
drill, feedback, lessons, UX iteration, bug fixes) needs the
user's pilot decisions: where, who, and when.

## 2026-12-08 — Phase 5: operator training materials

**Operator training materials (Phase 5 item 2) — done
locally.** New guide `docs/OPERATOR_TRAINING.md`: roles and
what each can do, login (auto-registration, min 8-char
password, self-signed warning), reading broadcasts, SOS
(Flood/Medical/Fire/Trapped/Other), the four check-in
statuses, operator broadcast rules (Critical only for real
immediate danger; a broadcast cannot be unsent), SOS status
flow OPEN → RESPONDING → ON-SCENE → RESOLVED, check-in
summary, audit log (operator + admin), role changes
(admin only; the user is logged out and must log in
again), backup, troubleshooting, a 30-minute practice
drill script, and a Do/Don't list.

**Verification:** every claim was checked against the real
code and UI — `app/routers/broadcasts.py`,
`sos.py`, `checkins.py`, `users.py`, `admin.py`,
`app/templates/index.html`, `app/static/app.js`. One
correction made during review: the audit log is visible to
operator AND admin, not admin-only; the User Roles block is
admin-only.

**Next:** pilot deployment (Phase 5 item 3) — needs the
user's pilot decisions: where, who, and when.

---

## Phase Completion Log

| Phase | Start Date | End Date | Status | Notes |
|-------|------------|----------|--------|-------|
| Phase 0 — Foundation | 2026-08-17 | 2026-08-30 | Completed | Repository and environment set up; superseded by Phase 1 completion |
| Phase 1 — Core Prototype | 2026-08-20 | 2026-08-31 | Completed | 5/5 tests in tests/phase-1 test log; behaviour unchanged by Phase 2 work |
| Phase 2 — Emergency System | 2026-09-01 | 2026-10-20 | Completed | Broadcast, check-in, dashboard and audit completed 2026-10-20; see tests/phase-2-test-log.md. Broadcast geographic targeting deferred to Phase 6 |
| Phase 3 — Security | 2026-10-30 | 2026-11-25 | Completed | Security headers, hashed sessions, rate limits, replay protection, HMAC broadcast signing, threat model, audit logging for failed logins/rate limits, CSP without 'unsafe-inline', CI/Dockerfile, router split; Path A (TLS-only, no E2E) accepted; all 4 suites pass (136/136); LAN WSS test passed; pushed as a0acb24, CI green 2026-11-26 (Tests run #1, success) |
| Phase 4 — Measurement | 2026-11-29 | - | In Progress | All 10 items done locally (pytest 10/10, measurements 7/7, pentest 37/37, resilience 12/12); 13 files delivered 2026-11-29, push + green CI pending (remote still e8794b9 on 2026-12-08) |
| Phase 5 — First Real Pilot | 2026-12-08 | - | In Progress | Deployment package done (Dockerfile HEALTHCHECK + docs/DEPLOYMENT.md); operator training materials done (docs/OPERATOR_TRAINING.md, verified against the real UI/API); pilot deployment, drill, feedback, lessons, UX iteration, bug fixes pending pilot decisions |
| Phase 6 — Geospatial Layer | - | - | Not Started | - |
| Phase 7 — Sensor Network | - | - | Not Started | - |
| Phase 8 — Resilient Networking | - | - | Not Started | - |
| Phase 9 — Portable Infrastructure | - | - | Not Started | - |
| Phase 10 — UAV Integration | - | - | Not Started | - |
| Phase 11 — Satellite Backhaul | - | - | Not Started | - |
| Phase 12 — Multi-Node Deployment | - | - | Not Started | - |
| Phase 13 — Research & Validation | - | - | Not Started | - |

---

## Key Decisions Log

| Date | Decision | Rationale | Impact |
|------|----------|-----------|--------|
| 2026-08-17 | Use MIT License | Open-source portfolio project, maximum adoption | Permissive, allows commercial use |
| 2026-08-17 | Python/FastAPI backend | Team familiarity, rich ecosystem, async support | Fast development, good WebSocket support |
| 2026-08-17 | HTML/CSS/JS frontend (no framework initially) | Simplicity, offline-first, no build step required | Lightweight, works offline, easy to deploy |
| 2026-08-17 | SQLite for edge storage | Zero-config, file-based, portable | Ideal for disconnected edge nodes |
| 2026-08-17 | 14-phase roadmap | Matches MASTER_PLAN.md structure | Clear progression, measurable milestones |
| 2026-11-25 | Path A: TLS-only, no E2E in Phase 3 | User decision; E2E would change offline-first UX and needs separate key-management design; HMAC broadcast signing kept (server is sole signer) | Accepted limitation documented in SECURITY.md, README.md, PROGRESS.md, ROADMAP.md; public-key signing deferred to future phase; Phase 3 marked complete without E2E |

---

## Blocker History

| Date | Blocker | Phase | Resolution | Resolution Date |
|------|---------|-------|------------|-----------------|
| - | - | - | - | - |

---

## Meeting Notes

### 2026-08-17 — Project Kickoff
**Attendees:** Project Lead  
**Summary:** Initialized repository with core documentation files. Established project structure and roadmap. Ready to begin Phase 0 foundation work.

**Action Items:**
- [ ] Initialize Git repository
- [ ] Set up development environment
- [ ] Create initial backend/frontend structure

---

*This progress log should be updated at the end of each work session. Each entry should be honest about challenges, not just successes.*