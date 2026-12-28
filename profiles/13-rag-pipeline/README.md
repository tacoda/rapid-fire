# 13 — Agents with knowledge (RAG)

Combine `document` (read files), `fp` (chunk), `state` (store), and `harness` (agent). An agent that searches a knowledge base before answering.

## What this proves

RAG on iii: index documents into state, expose a search function, allow the agent to call it. The agent grounds its answers in your data.

## Workers

- `document` (package://) — read files
- `fp` (package://) — chunking/transforms
- `state` (package://) — chunk storage
- `harness` + `session-manager` + `llm-router` + `provider-mistral` — agent
- `rag` (custom, path://) — indexing + search functions

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY=your-key-here

# Add some documents:
mkdir -p data/docs
echo "iii is a process communication engine" > data/docs/about.txt
echo "Workers register functions on the bus" > data/docs/workers.txt
```

## Demo

```sh
./switch 13
iii compose --up

# Index the documents:
iii call rag::index --json '{"dir":"data/docs"}'

# Ask the agent — it can call rag::search:
iii call harness::send --json '{
  "session_id": "rag-demo",
  "message": "What is iii? Use rag::search to find out.",
  "options": {"functions": {"allow": ["rag::search"]}}
}'
```

## Switch

```sh
./switch 13
iii compose --up
```
