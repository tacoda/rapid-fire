# 24 — AI-moderated content pipeline

User content → queue → agent classifies → auto-approve safe content, escalate flagged content to human reviewers.

## What this proves

AI classification with human escalation. Safe content is auto-approved; flagged content goes to a human review queue. The agent handles volume, humans handle edge cases.

## Workers

- `http` — content submission endpoint
- `queue` — moderation task distribution
- `harness` + `provider-mistral` — classification agent
- `approval-gate` — human review for flagged content
- `state` — moderation results
- `moderator` (custom, path://) — submission + classification

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 24
iii compose --up

# Submit safe content:
curl -X POST http://127.0.0.1:3111/moderate \
  -H 'Content-Type: application/json' \
  -d '{"content":"This is a perfectly nice comment!","user":"alice"}'

# Submit flagged content:
curl -X POST http://127.0.0.1:3111/moderate \
  -H 'Content-Type: application/json' \
  -d '{"content":"You are terrible","user":"bob"}'

# Check the moderation queue:
iii call moderator::queue --json '{}'
```

## Switch

```sh
./switch 24
iii compose --up
```
