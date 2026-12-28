# 121 — iii Cloud Auth

How authentication works for iii cloud (and the registry) — three methods, when to use each.

## Auth methods (in order of preference for automation)

1. **`III_TOKEN` env var** — `III_TOKEN=iii_... iii cloud deploy --env prod`
   Long-lived token, created in the console. Best for servers and simple CI.
2. **GitHub Actions OIDC** — `permissions: id-token: write` in the workflow; no long-lived secret at all. Best for CI.
3. **`iii cloud login`** — interactive code-approval session, stored locally. Best for humans on a laptop.

```bash
iii cloud login        # interactive: opens code approval in the console
iii cloud whoami       # who am I, which org, token scopes
iii cloud deploy       # deploy folder or --commit <sha>
iii cloud rollback     # roll back to previous (Ready) deployment
iii cloud logout       # drop the stored session
```

## Registry auth is the same idea, separate key

```bash
iii registry login     # GitHub sign-in at iii.dev/registry/sign-in -> org + API key
# REGISTRY_API_KEY / III_TOKEN used by iii build --publish (see profiles 112/119/120)
```

## Rules of thumb

| Situation | Use |
|---|---|
| Laptop, human | `iii cloud login` |
| GitHub Actions / CI | OIDC (`id-token: write`) |
| VPS, cron, scripts | `III_TOKEN` in env, never in files |
| Team registry publishing | `iii registry login` / `REGISTRY_API_KEY` |

- Tokens are scoped: cloud deploy tokens ≠ registry publish tokens
- Revoke from the console; rotate by creating a new token and deleting the old
- Never commit tokens — `.env.models` / `.env.*` stay gitignored; pass keys with `--env` at deploy time

## Try locally

```bash
./switch 121
iii compose --up
iii call cloudauth::methods --json '{}'
```
