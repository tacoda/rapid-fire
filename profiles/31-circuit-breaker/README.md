# 31 — Circuit breaker pattern

Protect downstream services with a circuit breaker. Track failures in state, open the circuit after N failures, half-open to test recovery.

## What this proves

Resilience patterns on the bus. State tracks failure counts; observers react to state changes. Circuit opens automatically, half-opens to test, closes on success.

## Workers

- `state` (package://) — failure tracking
- `http` (package://) — protected endpoint
- `breaker` (custom, path://) — circuit breaker logic

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 31
iii compose --up

# First calls succeed:
curl http://127.0.0.1:3111/api/flaky

# Trigger failures (simulate downstream down):
iii call breaker::simulate_failure --json '{}'

# After 3 failures, circuit opens:
curl http://127.0.0.1:3111/api/flaky  # → 503

# Reset:
iii call breaker::reset --json '{}'
```

## Switch

```sh
./switch 31
iii compose --up
```
