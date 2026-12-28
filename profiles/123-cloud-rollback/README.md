# 123 — iii Cloud Rollback

Rollback semantics: what is preserved vs reverted, and how to verify.

## Rollback

```bash
iii cloud rollback          # back to the last Ready deployment
iii cloud deployments       # list deployments + their status (Building / Ready / Failed / RolledBack)
iii cloud deploy --commit <sha>   # pin a known-good commit explicitly
```

## What rollback preserves vs reverts

| Preserved (never touched by rollback) | Reverted |
|---|---|
| `state::` data — all scopes/keys | worker versions in the compose |
| queue contents and in-flight jobs | config (`config_name` versions) |
| published `package://` artifacts in the registry | env keys added by the newer deploy (re-supply with `--env`) |
| logs and traces | |

- Data is durable by design — rollback changes **code**, not **state**. If a bad deploy corrupted data, restore from backup (self-hosted: profile 117 backup step) rather than rolling back.
- Only **Ready** deployments are rollback targets; a Failed build is never deployed.
- Pin instead of rollback when you know the good commit: `iii cloud deploy --commit <good-sha>`

## Verify after a rollback

```bash
iii cloud whoami
iii call <your-worker>::health --json '{}'     # health endpoint (profile 58)
iii cloud deployments                          # confirm status Ready
```

## Try locally

```bash
./switch 123
iii compose --up
iii call cloudrollback::semantics --json '{}'
```
