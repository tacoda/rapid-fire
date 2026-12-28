# 117 — Deploy Targets: iii cloud OR self-hosted VPS

Every profile so far runs on a **local engine** (`ws://127.0.0.1:49134`). This profile
shows the two production deploy targets: **self-serve on your own VPS**, or **iii cloud**.
(Part 3, profiles 121–124, goes deep on iii cloud auth/deploy/rollback/environments.)

## What it demonstrates

- **Deploy targets** — the same compose file deploys to local, VPS, or iii cloud; only `engine.url` and env keys change
- **Self-host on a VPS** — run the iii engine on any server you control
- **iii cloud** — managed hosting via the CLI
- The demo worker (`iiicloud::record` / `iiicloud::query`) is the app being deployed

## 1. Self-serve on a VPS

```bash
# On the VPS: install the same iii binary, then start the engine
curl -fsSL https://iii.dev/install.sh | sh   # engine + CLI
iii engine &                                    # listens on 0.0.0.0:49134

# Put TLS in front (Caddy example)
caddy reverse-proxy --from vps.example.com --to :49134

# On your machine: point the compose at the VPS instead of localhost
#   engine:
#     url: wss://vps.example.com
./switch 117
iii compose --up                                # workers connect to the remote engine
```

- Keys go in via flags, not files: `iii compose --up --env MISTRAL_API_KEY=$MISTRAL_API_KEY`
- Multi-environment: one VPS per environment (dev/staging/prod), same repo, different `engine.url`
- Backups: the state worker persists under its data dir — snapshot that dir on the VPS

## 2. iii cloud

```bash
./switch 117
iii login                                       # or III_TOKEN / OIDC in CI
iii deploy .                                    # deploy this folder (or a git commit)
iii deploy --rollback                           # back to last Ready deployment
```

- CI: `iii build --publish` first to prebuild environments, then deploy the commit
- See profiles 121–124 for auth, deploy, rollback, and multi-environment management

## Try it locally

```bash
./switch 117
iii compose --up
# demo API
curl -X POST localhost:8080/iiicloud/record -d '{"body":{"hello":"world"}}'
curl localhost:8080/iiicloud/query
# deploy planning functions
curl localhost:8080/deploy/targets
curl localhost:8080/selfhost/plan
curl localhost:8080/cloud/plan
```

## Functions

| Function | Purpose |
|---|---|
| `iiicloud::record` | POST a record (demo app) |
| `iiicloud::query` | GET all records (demo app) |
| `deploy::targets` | List the three deploy targets and what changes |
| `selfhost::plan` | VPS self-hosting checklist (install engine, TLS, env keys, backups) |
| `cloud::plan` | iii cloud checklist (login, deploy, rollback, CI prebuild) |
