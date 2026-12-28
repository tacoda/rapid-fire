# 22 — Safe code execution in microVMs

Agent writes code, runs it in an ephemeral microVM sandbox — not on your host. Untrusted code execution without the risk.

## What this proves

shell::exec with target: { kind: "sandbox" } forwards execution to a microVM. The agent can write and run arbitrary code without touching your host. Denylist applies to both host and sandbox.

## Workers

- `harness` + `provider-mistral` — agent
- `shell` — command execution (with sandbox target)
- `iii-sandbox` — microVM sandboxes (engine-level)
- `coder` (custom, path://) — coding task dispatcher

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 22
iii compose --up

# Ask the agent to write and run code:
iii call coder::run --json '{
  "task": "Write a Python function that computes fibonacci numbers and test it"
}'

# The agent writes code and executes it via shell::exec with
# target: { kind: "sandbox" } — runs in an ephemeral microVM.
```

## Switch

```sh
./switch 22
iii compose --up
```
