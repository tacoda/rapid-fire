# 18 — Supervisor spawns sub-agents

A supervisor agent uses `harness::spawn` to delegate work to sub-agents. Fan-out, parallel execution, collect results.

## What this proves

harness::spawn is the most powerful agentic primitive. One agent decomposes work, spawns sub-agents in parallel, and collects their results. Fan-out/fan-in on the bus.

## Workers

- `harness` + `session-manager` + `llm-router` + `provider-mistral` — agent runtime
- `shell` — sub-agent tool access
- `state` — result collection
- `coordinator` (custom, path://) — supervisor logic

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 18
iii compose --up

# Supervisor researches a topic across multiple aspects:
iii call coordinator::research --json '{
  "topic": "iii process communication engine",
  "aspects": ["architecture", "use cases", "comparison to alternatives"]
}'

# Each aspect gets its own sub-agent. Check results:
iii call coordinator::results --json '{"research_id":"<id>"}'
```

## Switch

```sh
./switch 18
iii compose --up
```
