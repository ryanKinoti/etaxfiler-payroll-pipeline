# 00 — Deployment runbook

How to run the payroll pipeline on a server with Docker compose (D-0007). Nothing is deployed today: this is the
path for someone who wants it on a machine other than their own laptop.

## What runs

```text
             server (Linux, Docker)
 ┌──────────────────────────────────────────────────────────┐
 │  reverse proxy (HTTPS, auth) :443 ──▶ api :8000 ──▶ gateway :8099 (mock)
 │                                         │
 │                                         └── volume payroll-data → /data/payroll.db
 └──────────────────────────────────────────────────────────┘
```

| Service | Image | Listens | State |
| --- | --- | --- | --- |
| `api` | built from `Dockerfile` (Python 3.13 slim, non-root user `payroll`) | 8000, published on 127.0.0.1 only | SQLite in the `payroll-data` volume |
| `gateway` | the same image, running `tools/serve_mock_gateway.py` | 8099, published on 127.0.0.1 only | in memory (forgets keys on restart) |

## 1. Prepare the server (once)

1. A small Linux VM (1 vCPU, 1 GB RAM is plenty) with Docker Engine and the compose plugin installed from Docker's
   own repository.
2. A firewall that allows only SSH and HTTPS (`ufw allow OpenSSH`, `ufw allow 443/tcp`, `ufw enable`).
3. A non-root user in the `docker` group to run the stack.

## 2. Deploy

```bash
git clone https://github.com/ryanKinoti/etaxfiler-payroll-pipeline.git
cd etaxfiler-payroll-pipeline
git checkout v0.1.0                      # deploy a tagged release, never a moving branch
docker compose up -d --build
curl -s http://127.0.0.1:8000/health     # {"status":"ok","version":"0.1.0"}
```

The ports are bound to 127.0.0.1, so nothing is reachable from outside until a reverse proxy is put in front.

## 3. Put HTTPS and access control in front

The API has **no authentication** (out of the assessment's scope). Never publish port 8000 directly. A reverse proxy
such as Caddy terminates HTTPS and can require a login before anything reaches the API:

```text
payroll.example.com {
	basic_auth {
		reviewer <bcrypt hash from `caddy hash-password`>
	}
	reverse_proxy 127.0.0.1:8000
}
```

## 4. Settings

Set in `compose.yaml` under `api.environment` (names and meanings in `.env.example`). This project holds no secrets;
a real gateway's credentials would come from a secrets manager (Doppler) as environment variables, never a file in
the repository.

| Variable | In compose | Why |
| --- | --- | --- |
| `GATEWAY_URL` | `http://gateway:8099` | the gateway container, by its compose name |
| `PAYROLL_DB_PATH` | `/data/payroll.db` (image default) | inside the volume, so it survives restarts |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` (image default) | listen inside the container |

## 5. Operate

| Task | Command |
| --- | --- |
| Status | `docker compose ps` (the API reports `healthy` from `/health`) |
| Logs | `docker compose logs -f api` (KRA PINs are masked in request lines, P-0002) |
| Run a file | `curl -F "file=@payroll.csv" http://127.0.0.1:8000/runs`, then `POST /runs/{id}/submit` |
| CLI inside the container | `docker compose exec api payroll runs` |
| Back up the database | `docker compose exec api python -c "import sqlite3; s=sqlite3.connect('/data/payroll.db'); d=sqlite3.connect('/data/backup.db'); s.backup(d)"` then copy `/data/backup.db` off the server |
| Upgrade | `git fetch --tags && git checkout vX.Y.Z && docker compose up -d --build` |
| Roll back | `git checkout <previous tag> && docker compose up -d --build` (the schema only ever adds tables, so an older version reads a newer database) |
| Stop | `docker compose down` (keeps the data) · `docker compose down -v` (deletes it) |

## 6. Before this is real production

1. **Authentication and authorisation** at the API, per client (not only a proxy login).
2. **The real gateway**: its URL and credentials from Doppler, and its idempotency window (how long it keeps keys).
3. **PostgreSQL** instead of SQLite once more than one operator or file arrives at a time; the storage layer is the
   only part that changes.
4. **A submission queue** that keeps retrying in the background, instead of a long `POST /submit` request.
5. **Monitoring**: uptime on `/health`, alerts on failed batches, and a tested restore of the backups.

Against my criteria for hosting (least cost, security, data ownership, transferability): one small VM is the least
cost; ports on 127.0.0.1 behind HTTPS and a login is the security baseline; the data stays in one volume on a machine
the client owns; and compose plus a tagged release moves to any Docker host unchanged.
