# 11-harness — setup

## 1. Add your API key

```sh
cp .env.models .env.models.local
# Edit .env.models.local and set ANTHROPIC_API_KEY
```

The compose file references `.env.models` — either edit it directly or
symlink your local copy.

## 2. Start

```sh
./switch 11
```

## 3. Send a message

```sh
iii call harness::send --json '{
  "session_id": "demo",
  "message": "What is 2+2? Reply with just the number."
}'
```

## 4. Watch the console

Open the iii console (the URL is printed on startup) to see the session
transcript render live as the agent thinks.

## What's happening

```
harness::send
  → session-manager (persist the message)
  → llm-router (pick a provider + model)
  → provider-anthropic (call the LLM)
  → session-manager (stream the response into the transcript)
  → console (render it live)
```

No custom code. Five package workers, composed via `worker-compose.yaml`.
