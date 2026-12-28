# 116 — Deploy Strategies: rolling, blue-green, canary, A/B

Four ways to release an update on iii, all driven by the same primitives: workers
register functions, the engine routes calls, state is durable across deploys.

## The four strategies

| Strategy | How it works | When to use | Risk |
|---|---|---|---|
| **Rolling** | Replace instances one at a time; health-checked (58) before the next | default for stateless workers | low |
| **Blue-green** | Deploy to a full parallel "green" set, switch traffic, keep "blue" warm for instant rollback (123) | when you need instant revert | medium (2× resources) |
| **Canary** | Route a small % of traffic to the new version, watch observation data (38/41/85/129), ramp up | when you have good metrics | low if % is small |
| **A/B** | Route by user segment/cookie to two versions, compare analytics (108/129), keep the winner | feature decisions, pricing, UX | medium (needs analytics) |

On iii cloud, deploy/rollback (121–124) handles the mechanics; the strategy is in
how you route calls. Self-hosted, the gateway (35/44) or a proxy in front of the
http worker does the routing.

## Try it

```bash
./switch 116
iii compose --up

iii call deploy::strategies --json '{}'
iii call deploy::plan --json '{"body":{"strategy":"canary","percent":10}}'

# demo app (record/query) to deploy "versions" against
curl -X POST localhost:8080/rolling/record -d '{"body":{"v":"1.0"}}'
curl localhost:8080/rolling/query
```

## Functions

| Function | Purpose |
|---|---|
| `deploy::strategies` | the four strategies with trade-offs |
| `deploy::plan` | steps for a given strategy (+ canary percent / A-B split) |
| `rolling::record` / `rolling::query` | demo app state |
