# 21 — Cross-session personalization

Agent remembers user preferences, facts, and context across conversations. Named memory banks, always-injected rules, pinned recollections.

## What this proves

The memory worker provides named banks of markdown rules that are always injected into the agent's context. Cross-session personalization without fine-tuning.

## Workers

- `memory` (package://) — durable cross-session memory
- `harness` + `session-manager` + `provider-mistral` — agent
- `state` — auxiliary storage
- `assistant` (custom, path://) — memory-aware chat

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 21
iii compose --up

# Tell the agent something to remember:
iii call assistant::chat --json '{
  "user": "alice",
  "message": "I prefer dark mode and terse responses. Remember this."
}'

# In a new session, the agent remembers:
iii call assistant::chat --json '{
  "user": "alice",
  "message": "How should I format my reports?"
}'
# The agent recalls the preference from the memory bank.
```

## Switch

```sh
./switch 21
iii compose --up
```
