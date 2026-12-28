# 11 — Basic agent turn

Wire up `harness` + `session-manager` + `llm-router` + `provider-mistral`. Send a message, watch the agent think and respond.

## What this proves

Five package workers compose into an agent. No custom code. harness::send starts a turn; the LLM responds; the transcript streams to session-manager.

## Workers

- `harness` (package://) — durable agent turn loop
- `session-manager` (package://) — transcript store
- `context-manager` (package://) — token budgeting
- `llm-router` (package://) — provider routing
- `provider-mistral` (package://) — Mistral API
- `console` (package://) — web UI

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY=your-key-here
```

## Demo

```sh
./switch 11
iii compose --up

iii call harness::send --json '{
  "session_id": "demo",
  "message": "What is 2+2? Reply with just the number."
}'

# Watch the console (URL printed on startup) for the live transcript.
```

## Switch

```sh
./switch 11
iii compose --up
```
