# 129 — Analytics & learnings (practice)

Data, analytics, and learnings are cross-cutting practices: they run at every
level — product analytics, agent evals, cost, business metrics — and feed back
to improve the system.

## What it demonstrates

- **Event stream** — `analytics::event` records events to state and publishes them durably to a queue topic (the same pattern as 28-pub-sub / 86-event-driven)
- **Metrics** — `analytics::metrics` aggregates events into counts by type (dashboard-ready; cf. 10-realtime-dashboard, 38-metrics-aggregator, 108-business-metrics)
- **Learnings loop** — `analytics::evaluate` scores a config against evals and **promotes it only if it beats the current best** (`analytics::profile`); this is the eval → improve loop of profile 20-agent-evals made concrete

## Try it

```sh
./switch 129
iii compose --up

curl -X POST localhost:8080/analytics/event -d '{"type":"click","data":{"button":"buy"}}'
curl -X POST localhost:8080/analytics/event -d '{"type":"error","data":{"where":"checkout"}}'
curl localhost:8080/analytics/metrics
# → {"total_events":2,"by_type":{"click":1,"error":1}}

curl -X POST localhost:8080/analytics/eval -d '{"score":0.82,"config":{"prompt":"v2"}}'
curl -X POST localhost:8080/analytics/eval -d '{"score":0.91,"config":{"prompt":"v3"}}'   # promoted
curl -X POST localhost:8080/analytics/eval -d '{"score":0.70,"config":{"prompt":"v4"}}'   # not promoted
curl localhost:8080/analytics/profile   # → best = v3 @ 0.91
```

## Where this practice already lives in the repo

| Practice | Profiles | Part |
|---|---|---|
| Observation / data-gathering — *any data that can inform a future product/platform decision*: logs, traces, metrics, events, evals, agent logs, audit trails | 20, 38, 41–43, 85, 112, 118, 119, 129 | 1–3 |
| Analytics & learnings (evals, metrics, feedback loops) | 20, 81, 88–90, 108, 129 | 1–3 |
| Testing & verification (functions, state, routes, CI suites) | 128, 14 | woven from 1 |
| Security & access (authn/z, RBAC, secrets, sandbox) | 61–64, 23, 83 | 2 |
| Resilience (rate limit, cache, circuit breaker, bulkhead, health, idempotency) | 29–31, 54, 58–60, 115 | 1–2 |
| Compliance & audit (audit log, retention, tenancy) | 112, 70, 113 | 3 |
| Cost management | 81 | 2 |
| Configuration & flags | 36, 124 | 1, 3 |
| Incident response | 23, 118 | 1–2 |
| Release & deployment | 116, 117, 121–124 | 3 |
| Documentation (every profile is a README) | all 129 | 1–3 |

Practices are not a section you visit once — they are woven through every part.
