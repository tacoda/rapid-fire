# 25 — Autonomous web research

Agent plans searches, fetches pages via `scrapling`, extracts key information with `fp`, synthesizes findings. Autonomous web research.

## What this proves

Agentic web research: the agent decides what to search for, fetches pages using scrapling, extracts relevant content with fp, and synthesizes a report. Autonomous information gathering.

## Workers

- `scrapling` (package://) — web fetching
- `fp` (package://) — content extraction
- `harness` + `provider-mistral` — research agent
- `state` — research results
- `researcher` (custom, path://) — research orchestrator

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 25
iii compose --up

# Ask the agent to research a topic:
iii call researcher::investigate --json '{
  "question": "What are the key features of the iii process communication engine?"
}'

# The agent plans searches, fetches pages, extracts content, and synthesizes.
# Check results:
iii call researcher::results --json '{"research_id":"<id>"}'
```

## Switch

```sh
./switch 25
iii compose --up
```
