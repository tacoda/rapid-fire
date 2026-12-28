# 112 — audit-log: Publish Your Custom Worker

A hash-chained immutable audit trail worker — **and a walkthrough of publishing
it to your team's registry** so anyone can use it with `package://`.

## The worker

`audit_log::record` appends an immutable entry (hash-chained) to the trail.
`audit_log::query` / `verify` / `export` read and validate it.

## Publishing workflow

### 1. Add a build script to your compose file

```yaml
containers:
  audit_log:
    worker: path://./workers/audit_log
    scripts:
      build: .venv/bin/python -m py_compile workers/audit_log/main.py
      run: .venv/bin/python workers/audit_log/main.py
```

### 2. Build the bundle locally

```bash
iii build              # → .iii/build/audit_log.tar.gz
```

### 3. Sign in to your team's registry

```bash
iii registry login     # saves token to ~/.iii/credentials.toml
iii registry whoami
```

### 4. Publish as a private team worker

```bash
iii build --publish    # → package://yourteam/audit-log:0.1.0
```

Auth order: `REGISTRY_API_KEY` env → `~/.iii/registry-api-key` →
iii cloud session (`iii cloud login`) → `III_TOKEN` → GitHub Actions key.

### 5. Consumers install it

```yaml
# In any compose file:
containers:
  audit:
    worker: package://yourteam/audit-log
    version: "0.1.0"
```

```bash
iii compose build      # downloads the private worker (uses saved registry token)
iii compose --up
```

### 6. Deploy to iii cloud

```bash
iii cloud login
iii cloud deploy       # sends .iii/cloud/ compose + lock
iii cloud rollback     # if needed
```

## Versioning

Bump the version in your compose/lock, rebuild, re-publish:

```bash
# version: "0.2.0" in worker-compose.yaml
iii build --publish    # → package://yourteam/audit-log:0.2.0
```

Consumers pin versions in their lock file — `iii compose build` resolves exact versions.

## Try it locally

```bash
./switch 112
iii compose --up

# Record audit entries
curl -X POST http://127.0.0.1:3111/audit_log/record \
  -H 'Content-Type: application/json' \
  -d '{"action":"user.login","actor":"alice","resource":"/dashboard"}'

# Query and verify
curl http://127.0.0.1:3111/audit_log/query
curl http://127.0.0.1:3111/audit_log/verify
curl http://127.0.0.1:3111/audit_log/export
```
