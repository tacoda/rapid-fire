# 122 — iii Cloud Deploy & Delivery (CI/CD to iii)

Deploy to iii cloud from a folder or a git commit — and the full CI delivery pipeline that ships every merge.

## Deploy

```bash
iii cloud login
iii cloud deploy .                 # deploy this folder
iii cloud deploy --commit <sha>    # deploy a git commit (CI path)
iii cloud rollback                 # back to last Ready deployment (profile 123)
iii cloud whoami
```

- `.iiicloudignore` — same idea as `.gitignore`: keep `.venv`, `.env.*`, secrets out of the deployed bundle
- **CI prebuilt environments**: run `iii build --publish` in CI first; the deploy then reuses the built environment instead of rebuilding on the cloud machine

## Delivery pipeline (GitHub Actions example)

```yaml
# .github/workflows/deliver.yml — every push to main delivers to iii cloud
name: deliver
on:
  push:
    branches: [main]
jobs:
  deliver:
    runs-on: ubuntu-latest
    permissions:
      id-token: write        # OIDC — no long-lived secret needed (profile 121)
    steps:
      - uses: actions/checkout@v4
      - name: Install iii
        run: curl -fsSL https://iii.dev/install.sh | sh
      - name: Prebuild the environment
        run: iii build --publish .        # cacheable build artifact
      - name: Deploy the commit
        run: iii cloud deploy --commit ${{ github.sha }} --env prod
      - name: Rollback on failure
        if: failure()
        run: iii cloud rollback
```

Fallback with a token instead of OIDC: `env: III_TOKEN: ${{ secrets.III_TOKEN }}`.

## Delivering to your own VPS instead

Same pipeline, different target — build the package and push it to the VPS over SSH:

```yaml
      - name: Ship to VPS
        run: |
          iii build --publish .
          rsync -az . user@vps.example.com:/srv/app/
          ssh user@vps.example.com 'cd /srv/app && iii compose --up --env MISTRAL_API_KEY=$MISTRAL_API_KEY'
```

(see profile 117 for self-hosting; 116 for deploy strategies; 44 for multi-server)

## Try locally

```bash
./switch 122
iii compose --up
iii call clouddeploy::run --json '{"body":{"command":"iii cloud whoami"}}'
iii call delivery::pipeline --json '{}'   # returns the workflow YAML above
```
