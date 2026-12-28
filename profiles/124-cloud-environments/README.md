# 124 — iii Cloud Environments

Multi-environment management: dev / staging / prod, per-env keys, machine groups, config versions.

## Environments

```bash
iii cloud env list                          # dev, staging, prod...
iii cloud env add staging                   # create an environment
iii cloud deploy . --env staging           # deploy to a specific environment
iii cloud deploy --commit <sha> --env prod
iii cloud env remove staging
```

## Per-environment keys with `--env` flag on keys

```bash
# keys are set per environment, never in the repo
iii cloud deploy . --env prod --env MISTRAL_API_KEY=$MISTRAL_API_KEY
iii cloud deploy . --env staging --env MISTRAL_API_KEY=$MISTRAL_TEST_KEY
iii cloud env keys --env prod              # list key NAMES (values stay secret)
```

## Machine groups & config versions

- **Machine groups** — pin an environment to a group of machines (e.g. `prod` = 3 machines, `staging` = 1)
- **Config versions** — every deploy records a config version; `iii cloud rollback` moves to the previous one (profile 123)
- Promote between environments by deploying the same commit:

```bash
SHA=$(git rev-parse HEAD)
iii cloud deploy --commit $SHA --env staging
# ...verify...
iii cloud deploy --commit $SHA --env prod --env MISTRAL_API_KEY=$MISTRAL_API_KEY
```

## Try locally

```bash
./switch 124
iii compose --up
iii call cloudenvs::plan --json '{}'
```
