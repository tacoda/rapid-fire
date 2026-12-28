# 27 — Automated refactoring with PRs

Agent analyzes a codebase, creates an isolated worktree, makes changes, runs tests, opens a PR — all gated by human approval.

## What this proves

Automated refactoring with safety rails: the agent works in an isolated worktree, runs tests before opening a PR, and a human approves the merge. High-autonomy coding with human oversight.

## Workers

- `queue` + `state` — job tracking
- `worktree` — isolated git worktrees
- `shell` — code analysis + testing
- `github` — PR creation
- `harness` + `provider-mistral` — migration agent
- `approval-gate` — merge approval
- `migrator` (custom, path://) — pipeline orchestrator

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY

cp profiles/27-code-migrator/.env.forge .env.forge
# Edit .env.forge — set GITHUB_TOKEN
```

## Demo

```sh
./switch 27
iii compose --up

# Start a migration:
iii call migrator::start --json '{
  "repo": "./data/repo",
  "task": "Migrate all Python 2 print statements to Python 3"
}'

# Watch it move through: analyze → worktree → refactor → test → PR → approve:
iii call migrator::status --json '{}'
```

## Switch

```sh
./switch 27
iii compose --up
```
