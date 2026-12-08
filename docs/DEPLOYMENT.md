# NirapodNet Deployment Guide (Phase 5 — First Real Pilot)

How to run NirapodNet on the pilot machine: one Docker
container, one SQLite database in a Docker volume, TLS with a
self-signed certificate. No cloud account is needed; the whole
pilot runs on the local network.

## What the package is

- `Dockerfile` — builds the image (`python:3.12-slim`,
  requirements, the `app/` code). It has a healthcheck: the
  container reports healthy when `GET /api` answers.
- `docker-compose.yml` — the service: builds the image, maps
  port 8000, keeps the database in the `nirapodnet-data`
  volume, restarts unless stopped. The signing key is
  mandatory and has no default.
- `docker-compose.tls.yml` — override for TLS: mounts
  `./certs/cert.pem` and `./certs/key.pem`, sets
  `NIRAPODNET_HTTPS=1`, runs uvicorn with the certificate.
- `.env.example` — copy to `.env` and fill in. Only
  placeholders; never commit a real `.env`.

## Prerequisites

- Docker Engine with the Compose plugin, on a Linux machine
  that stays on during the pilot (the pilot server).
- Port 8000 free on that machine.
- The machine's LAN IP address (from `hostname -I`).

## Deploy, step by step

### 1. Get the code

```bash
git clone https://github.com/shihab-collab/NirapodNet.git
cd NirapodNet
```

For an update later: `git pull` then step 5 again with
`--build` (see "Updating").

### 2. Create `.env`

```bash
cp .env.example .env
```

Fill in three values:

- `NIRAPODNET_SIGNING_KEY` — generate one:
  `openssl rand -hex 32`. It has no default on purpose: a
  publicly known default would let anyone forge broadcast
  signatures. Compose stops with an error if it is unset.
- `NIRAPODNET_ADMIN_USERNAME` and
  `NIRAPODNET_ADMIN_PASSWORD` — the first admin account.
  Change both before the FIRST start. Changing them later
  does not change the existing admin account (bootstrap only
  runs when the user does not exist yet). Use a password that
  is not in any test file.

### 3. TLS certificate (recommended)

Generate a self-signed certificate for the server's LAN IP
(replace `192.168.1.19` with the real one):

```bash
mkdir -p certs
openssl req -x509 -newkey rsa:2048 -keyout certs/key.pem \
  -out certs/cert.pem -days 365 -nodes \
  -subj "/CN=192.168.1.19" \
  -addext "subjectAltName=IP:192.168.1.19"
```

Browsers will show "Not secure" for a self-signed
certificate. That is expected: the traffic is still
encrypted. The pilot team taps "Proceed" (or "Advanced" →
"Proceed") once, on their own server.

### 4. Start

Plain HTTP (trusted LAN only):

```bash
docker compose up -d
```

With TLS:

```bash
docker compose -f docker-compose.yml -f docker-compose.tls.yml up -d
```

### 5. Verify

```bash
docker compose ps        # app should show (healthy)
docker compose logs -f app
```

Then, from a second device on the same Wi-Fi:

1. Open `https://192.168.1.19:8000` (your real LAN IP).
2. Register a user and log in.
3. Log in as the admin, promote one user to operator
   (`PATCH /api/admin/users/{id}/role` with
   `{"role": "operator"}`), and send a test broadcast.
4. Check the second device receives it, and send one SOS
   and one check-in.

If all four work, the pilot server is ready.

## Updating

```bash
git pull
docker compose up -d --build
docker compose ps        # wait for (healthy)
```

The database lives in the `nirapodnet-data` volume, so a
rebuild does not delete it. Never delete the volume unless
you mean to erase all pilot data.

## Backup and restore

Take a backup before every drill (admin only):

```bash
curl -s -H "Authorization: Bearer <ADMIN_TOKEN>" \
  http://localhost:8000/api/admin/backup -o backup.db
```

The file is a SQLite database (`SQLite format 3` at the
start). To restore it:

```bash
docker compose down
docker run --rm -v nirapodnet-data:/app/data \
  -v "$PWD:/backup" alpine \
  cp /backup/backup.db /app/data/nirapodnet.db
docker compose up -d
```

## Pilot-day checklist

- [ ] Server up, `docker compose ps` shows (healthy).
- [ ] TLS on (URL starts with `https://`).
- [ ] Admin account works; at least one operator promoted.
- [ ] Test broadcast received on a second device.
- [ ] Test SOS and check-in sent from a second device.
- [ ] Backup taken before the drill (`backup.db` saved).

## Troubleshooting

| Problem | Cause / fix |
|---|---|
| `Set NIRAPODNET_SIGNING_KEY in .env` | The signing key is empty or `.env` is missing. Fill it in (step 2). |
| Port 8000 already in use | Another server is running there. Stop it, or change the `ports:` mapping. |
| Container shows (unhealthy) | The app did not answer `/api`. Read `docker compose logs app` — a bad `.env` or a missing certificate is the usual cause. |
| `cert.pem` not found | The TLS override mounts `./certs/cert.pem`. Generate it (step 3) or start without the TLS override. |
| `database is locked` | Two servers share one database file, or a very heavy burst. Use one container only; the app already runs SQLite in WAL mode. |
| Login fails after an update | The database is intact; check that the container is the new build (`docker compose up -d --build`) and that `.env` was not overwritten. |

## Known limits (do not hide them)

- Single server, single SQLite file: no failover. If the
  pilot machine dies, the pilot stops until it is back.
  Take backups before every drill.
- TLS only, no end-to-end encryption: the server sees
  message contents. See `docs/SECURITY.md`.
- The container runs as root inside the container. That is
  acceptable for a LAN pilot; it is not a public-server
  setup.
- The certificate is self-signed, so browsers warn about it.
