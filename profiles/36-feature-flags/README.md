# 36 — Runtime feature flags

Toggle features at runtime without redeploying. Flags stored in state, checked via HTTP middleware. Support percentage rollouts and user targeting.

## What this proves

State as a configuration store for runtime toggles. HTTP handlers check flags before executing. Change flags via iii call, no restart needed.

## Workers

- `http` (package://) — feature-gated endpoints
- `state` (package://) — flag storage
- `flags` (custom, path://) — flag evaluation

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 36
iii compose --up

# Feature is off by default:
curl http://127.0.0.1:3111/new-feature  # → 404

# Enable the feature:
iii call flags::set --json '{"flag":"new_feature","enabled":true}'

# Now it works:
curl http://127.0.0.1:3111/new-feature  # → 200

# Percentage rollout (50%):
iii call flags::set --json '{"flag":"beta_feature","enabled":true,"percentage":50}'
```

## Switch

```sh
./switch 36
iii compose --up
```
