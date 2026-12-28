# 121 — iii Cloud Auth

login, III_TOKEN, OIDC in CI, whoami

## iii cloud commands

```bash
iii cloud login       # code approval in console
iii cloud whoami      # who am I / what is III_TOKEN for
iii cloud deploy      # deploy folder or --commit <sha>
iii cloud rollback    # roll back to previous deployment
iii cloud logout
```

## Auth methods (in order)

1. `III_TOKEN=iii_... iii cloud deploy --env prod`
2. GitHub Actions OIDC (`permissions: id-token: write`)
3. `iii cloud login` session

## Try locally

```bash
./switch 121
iii compose --up
```
