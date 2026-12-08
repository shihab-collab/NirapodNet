# NirapodNet — Project Roadmap

## Overview
This roadmap tracks the development of NirapodNet through 14 phases (Phase 0–13). Each phase represents a major milestone with specific deliverables. Progress is tracked using checkboxes.

---

## Phase 0 — Foundation
**Goal:** Establish core development environment and foundational skills.

- [x] Set up Python development environment
- [x] Configure Git and GitHub repository
- [x] Set up Linux development environment (WSL or native)
- [ ] Configure VS Code with extensions (Python, Docker, GitLens)
- [ ] Learn networking fundamentals (TCP/IP, WebSockets, HTTP)
- [ ] Build basic web development skills (HTML, CSS, JavaScript)
- [x] Create initial project structure and documentation

**Target Completion:** Week 1-2

---

## Phase 1 — Core Prototype
**Goal:** Build a working LAN messaging system with a local server.

- [x] Design local network communication protocol
- [x] Implement FastAPI/Flask backend server
- [x] Create WebSocket-based real-time messaging
- [x] Build basic frontend (HTML/CSS/JS) for messaging
- [x] Implement user registration and login (local only)
- [x] Test multi-device communication on same LAN
- [x] Document API endpoints and message formats
- [ ] Create Docker Compose for local development

**Target Completion:** Week 3-4

---

## Phase 2 — Emergency System
**Goal:** Implement core emergency communication features.

- [x] Design role-based access control (Admin, Operator, Responder, User)
- [x] Implement authentication with secure password hashing (bcrypt/argon2)
- [x] Build Emergency Broadcast system
  - [x] Authenticated broadcast messages
  - [x] Priority levels (Critical, High, Medium, Low — implemented 2026-10-20; info/warning remain accepted as legacy aliases)
  - [ ] Geographic targeting
- [x] Implement SOS System
  - [x] SOS request with location, type, description
  - [x] Incident ID assignment
  - [x] Routing to operator dashboard
- [x] Implement Safety Check-In
  - [x] Four status options (Safe, Need Help, Not at Location, Unable to Respond)
  - [x] Aggregation dashboard for operators
- [x] Build operator/admin dashboard UI
- [x] Add audit logging for critical actions

**Target Completion:** Week 5-7

> Note (2026-10-20): Geographic targeting for broadcasts is deferred to Phase 6 (Geospatial Layer) — user areas/locations do not exist before that phase, and phases proceed serially. In Phase 2 a broadcast targets the whole local network. That checkbox stays open until Phase 6. All other Phase 2 items are complete; see `tests/phase-2-test-log.md`.

---

## Phase 3 — Security
**Goal:** Harden the system with comprehensive security measures.

- [ ] Implement end-to-end encryption for messages *(deferred — Path A: TLS-only accepted as Phase 3 outcome; see note below)*
- [x] Add message signing for emergency broadcasts (HMAC-SHA256)
- [x] Implement replay protection (unique IDs, timestamps, sequences; WebSocket seq/ts + Idempotency-Key)
- [x] Conduct threat modeling exercise (docs/SECURITY.md with OWASP Top 10 self-review)
- [x] Implement rate limiting and DoS protection (login 10/min/IP+user, writes 120/min/user, WS 30/10s)
- [x] Add input validation and sanitization (control-char rejection, whitespace stripping)
- [x] Secure WebSocket connections (WSS) — verified on LAN 2026-11-25: self-signed cert, second device (192.168.1.2) connected via wss: with a one-time ticket; see docs/SECURITY.md
- [x] Implement session management with secure tokens (SHA-256 hashed, 24h expiry, 5-session cap, role-change invalidation)
- [x] Add security headers (CSP, HSTS, etc.) — CSP without 'unsafe-inline' (7 style= removed, .hidden class used)
- [ ] Perform security testing (OWASP Top 10) — self-review in docs/SECURITY.md; formal penetration test deferred to Phase 4
- [x] Document security architecture and threat model (docs/SECURITY.md)
> Note (2026-11-25): Phase 3 completed. End-to-end encryption is deliberately not ticked: messages are TLS-only in transit and stored in clear text. Decision (2026-11-25, user chose Path A): the TLS-only limit is accepted as the Phase 3 outcome — no E2E code is written, and the limit is documented in docs/SECURITY.md, README.md and PROGRESS.md as an accepted limitation. If E2E is ever needed, it is a new phase of work. WSS is deployment-dependent: the frontend already uses wss: over HTTPS and TLS is documented, but no certificate is bundled. LAN WSS test passed 2026-11-25: second device (192.168.1.2) connected over https://192.168.1.19:8000 with a self-signed certificate, registered, logged in, got a WS ticket and connected via wss:; SOS, check-ins and broadcasts worked from both devices (see docs/SECURITY.md). Broadcast signing is HMAC (server-side tamper evidence), not public-key verification. Completion work 2026-11-25: failed-login/rate-limit audit logging, CSP without 'unsafe-inline', docs/API.md and docs/SECURITY.md updated, CI workflow + Dockerfile (Docker build verified by CI on commit a0acb24: Tests run #1, success, 2026-11-26), router split (app/main.py 1,624 → 110 lines, routes in app/routers/). Suites after the split: Phase 2 44/44, Phase 3 34/34, audit 40/40, completion 18/18. See tests/run_phase3_checks.py (34/34) and the Phase 3 entry in PROGRESS.md.


**Target Completion:** Week 8-10

---

## Phase 4 — Measurement
**Goal:** Establish performance baselines and reliability metrics.

- [x] Build automated testing framework (pytest) - done 2026-11-29: pytest.ini, requirements-test.txt, tests/conftest.py, tests/test_smoke.py (10/10), CI runs pytest
- [x] Implement latency measurement (end-to-end, broadcast propagation) - done 2026-11-29: REST p95 ~15 ms, broadcast ~15 ms to 5 WS clients (docs/BENCHMARKS.md)
- [x] Measure throughput under various loads - done 2026-11-29: 111 req/s (10 threads, POST /messages)
- [x] Test packet loss and delivery reliability - done 2026-11-29: 20/20 messages counted back through GET /messages
- [x] Load test with 10, 20, 50 concurrent users - done 2026-11-29: 10/10, 20/20, 50/50 success; p95 grows 294 ms -> 1,410 ms -> 5,789 ms (see PROGRESS.md note)
- [x] Security penetration testing - done 2026-11-29: automated self-assessment, tests/run_phase4_pentest.py, 37/37 (docs/PENTEST.md). Formal external pen test still out of scope.
- [x] Resilience testing (network partition, node failure) - done 2026-11-29: tests/run_phase4_resilience.py, 12/12 - restart persistence, backup/restore, SIGKILL mid-burst, abrupt WS disconnects (docs/RESILIENCE.md). No multi-node partition exists in this single-server deployment.
- [x] Document test methodology and results - done 2026-11-29: docs/BENCHMARKS.md + docs/BENCHMARKS.json, regenerated by tests/run_phase4_measurements.py
- [x] Set up CI/CD pipeline with automated tests - done in Phase 3, extended 2026-11-29 with the pytest step and the measurements step
- [x] Create performance benchmark reports - done 2026-11-29: docs/BENCHMARKS.md (first baseline)

**Target Completion:** Week 11-12

---

## Phase 5 — First Real Pilot
**Goal:** Deploy in a controlled real-world environment with real users.

- [x] Prepare deployment package (Docker, configuration) — done 2026-12-08: Dockerfile HEALTHCHECK + docs/DEPLOYMENT.md (prerequisites, .env, TLS cert, start/verify, update, backup/restore, pilot-day checklist, troubleshooting, known limits); healthcheck command verified against a live server (exit 0 up, non-zero down); Docker build verified by CI on push
- [x] Create operator training materials — done 2026-12-08: docs/OPERATOR_TRAINING.md (roles, login, SOS, check-in, broadcast rules, SOS status flow, audit log, admin tasks, troubleshooting, 30-min drill script, Do/Don't); verified against the real routers and UI; one correction (audit log is operator + admin, roles are admin-only)
- [ ] Conduct school/community pilot deployment
- [ ] Run structured emergency drill scenario
- [ ] Collect user feedback and usability data
- [ ] Document lessons learned
- [ ] Iterate on UX based on pilot feedback
- [ ] Fix critical bugs identified during pilot

**Target Completion:** Week 13-15

---

## Phase 6 — Geospatial Layer
**Goal:** Add offline-capable mapping and location features.

- [ ] Integrate offline map tiles (MapLibre/Leaflet with MBTiles)
- [ ] Implement GPS location capture and display
- [ ] Build shelter management system
  - [ ] Shelter CRUD with capacity, resources, contacts
  - [ ] Occupancy tracking
- [ ] Implement rescue team tracking
  - [ ] Team registration, location, status, capabilities
- [ ] Add map layers:
  - [ ] Shelters
  - [ ] Hospitals
  - [ ] Rescue teams
  - [ ] Communication nodes
  - [ ] Incidents
  - [ ] Safe zones
  - [ ] Flood zones
- [ ] Implement offline map caching strategy
- [ ] Add geofencing and proximity alerts

**Target Completion:** Week 16-19

---

## Phase 7 — Sensor Network
**Goal:** Deploy physical flood and environmental monitoring sensors.

- [ ] Design sensor node hardware (ESP32/STM32 + sensors)
- [ ] Implement firmware for water level, rainfall, temperature, humidity
- [ ] Build sensor data ingestion pipeline
- [ ] Implement sensor node registration and management
- [ ] Create sensor dashboard with real-time telemetry
- [ ] Add historical data visualization (charts, trends)
- [ ] Implement sensor health monitoring (battery, signal, connectivity)
- [ ] Design data validation and outlier detection
- [ ] Test sensor nodes in field conditions
- [ ] Document sensor deployment procedures

**Target Completion:** Week 20-24

---

## Phase 8 — Resilient Networking
**Goal:** Implement mesh networking, LoRa, and store-and-forward synchronization.

- [ ] Research and select mesh networking technology (Wi-Fi mesh, BATMAN, etc.)
- [ ] Implement multi-hop mesh routing
- [ ] Integrate LoRa for long-range low-bandwidth telemetry
- [ ] Build edge node/local server capability
- [ ] Implement store-and-forward event queue
  - [ ] Persistent local storage (SQLite)
  - [ ] Unique event IDs, timestamps, source identifiers
  - [ ] Conflict resolution and duplicate detection
- [ ] Implement authenticated synchronization protocol
- [ ] Test network partition and recovery scenarios
- [ ] Document resilient networking architecture

**Target Completion:** Week 25-30

---

## Phase 9 — Portable Infrastructure
**Goal:** Build deployable solar-powered communication nodes.

- [ ] Design portable node hardware architecture
  - [ ] Solar panel sizing and charge controller
  - [ ] Battery management system
  - [ ] Router/mesh radio integration
  - [ ] LoRa gateway integration
  - [ ] Weatherproof enclosure design
- [ ] Build node provisioning and configuration system
- [ ] Implement remote node monitoring (health, power, connectivity)
- [ ] Test node deployment at multiple sites
- [ ] Validate power autonomy (battery life, solar charging)
- [ ] Document deployment guide and bill of materials

**Target Completion:** Week 31-35

---

## Phase 10 — UAV Integration
**Goal:** Integrate drone-based situational awareness and communication relay.

- [ ] Select UAV platform and communication payload
- [ ] Implement UAV telemetry ingestion (GPS, attitude, battery)
- [ ] Build camera/video stream integration
- [ ] Implement UAV as communication relay node
- [ ] Create UAV mission planning interface
- [ ] Add UAV tracking to geospatial dashboard
- [ ] Test aerial relay between disconnected ground nodes
- [ ] Implement safety procedures (geofencing, return-to-home)
- [ ] Document UAV integration and regulatory compliance

**Target Completion:** Week 36-41

---

## Phase 11 — Satellite Backhaul
**Goal:** Integrate commercial satellite connectivity as optional backhaul.

- [ ] Research and select satellite terminal (Starlink, etc.)
- [ ] Implement gateway node with satellite failover
- [ ] Build connection health monitoring
- [ ] Implement traffic routing (local vs. satellite)
- [ ] Test satellite backhaul in field conditions
- [ ] Validate graceful degradation when satellite unavailable
- [ ] Document satellite integration architecture
- [ ] Create cost/benefit analysis for satellite backhaul

**Target Completion:** Week 42-45

---

## Phase 12 — Multi-Node Deployment
**Goal:** Large-scale field testing with ~20 communication nodes.

- [ ] Design 20-node deployment topology
- [ ] Procure and configure all hardware
- [ ] Deploy nodes at strategic locations
- [ ] Conduct end-to-end system testing
- [ ] Measure communication range, latency, reliability
- [ ] Test multi-node mesh routing
- [ ] Validate sensor network integration
- [ ] Test UAV relay in multi-node environment
- [ ] Document deployment procedures and topology

**Target Completion:** Week 46-52

---

## Phase 13 — Research & Validation
**Goal:** Analyze data, publish findings, and prepare for real-world deployment.

- [ ] Analyze performance data from all phases
- [ ] Conduct failure analysis and root cause investigation
- [ ] Write research paper(s) on key findings
- [ ] Prepare conference submissions
- [ ] Create project website and documentation
- [ ] Produce demonstration videos
- [ ] Compile deployment report
- [ ] Prepare presentation materials
- [ ] Define operational procedures for authorized disaster response
- [ ] Plan sustainability and handover strategy

**Target Completion:** Week 53-60

---

## Progress Summary

| Phase | Status | Target Weeks | Actual Completion |
|-------|--------|--------------|-------------------|
| Phase 0 — Foundation | [x] Completed | 1-2 | 2026-08-30 |
| Phase 1 — Core Prototype | [x] Completed | 3-4 | 2026-08-31 |
| Phase 2 — Emergency System | [x] Completed | 5-7 | 2026-10-20 |
| Phase 3 — Security | [x] Completed | 8-10 | 2026-11-25 |
| Phase 4 — Measurement | In Progress | 11-12 | Started 2026-11-29 |
| Phase 5 — First Real Pilot | In Progress | 13-15 | Started 2026-12-08; deployment package done |
| Phase 6 — Geospatial Layer | [ ] Not Started | 16-19 | - |
| Phase 7 — Sensor Network | [ ] Not Started | 20-24 | - |
| Phase 8 — Resilient Networking | [ ] Not Started | 25-30 | - |
| Phase 9 — Portable Infrastructure | [ ] Not Started | 31-35 | - |
| Phase 10 — UAV Integration | [ ] Not Started | 36-41 | - |
| Phase 11 — Satellite Backhaul | [ ] Not Started | 42-45 | - |
| Phase 12 — Multi-Node Deployment | [ ] Not Started | 46-52 | - |
| Phase 13 — Research & Validation | [ ] Not Started | 53-60 | - |

---

## Milestone Gates

Each phase must pass these gates before proceeding:

1. **Functional** — Core features work as specified
2. **Tested** — Automated and manual tests pass
3. **Documented** — Architecture, API, and deployment docs updated
4. **Reviewed** — Code review and security review completed
5. **Measured** — Performance benchmarks recorded

---

*Last Updated: 2026-11-25*
*Version: 1.0*