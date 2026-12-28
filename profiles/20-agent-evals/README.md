# 20 — Agent quality testing

Run the same prompt N times, score outputs, track regressions. Catch when an agent gets worse before your users do.

## What this proves

Eval-driven development for agents. Run the same prompt repeatedly, score outputs, track averages over time. Catch regressions before users do.

## Workers

- `harness` + `provider-mistral` — agent under test
- `state` — eval results storage
- `evaluator` (custom, path://) — eval runner + scorer

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 20
iii compose --up

# Run an eval (5 runs of the same prompt):
iii call evaluator::run --json '{
  "name": "math_basic",
  "prompt": "What is 15 * 7? Reply with just the number.",
  "runs": 5,
  "expected": "105"
}'

# Score each run:
iii call evaluator::score --json '{"eval_key":"...","run":0,"score":1.0,"notes":"correct"}'

# Check results:
iii call evaluator::results --json '{"name":"math_basic"}'
```

## Switch

```sh
./switch 20
iii compose --up
```
