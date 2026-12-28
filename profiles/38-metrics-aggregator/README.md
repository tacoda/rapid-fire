# 38 — Metrics collection and aggregation

Collect counters, gauges, and histograms. Aggregate over time windows. Expose via HTTP for scraping. State tracks raw metrics, cron triggers aggregation.

## What this proves

State for raw metric storage, cron for periodic aggregation, http for exposition. A complete metrics pipeline.

## Workers

- `state` (package://) — raw + aggregated metrics
- `cron` (package://) — aggregation schedule
- `http` (package://) — metrics endpoint
- `metrics` (custom, path://) — collection + aggregation

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 38
iii compose --up

# Record some metrics:
iii call metrics::counter --json '{"name":"requests","value":1}'
iii call metrics::counter --json '{"name":"requests","value":1}'
iii call metrics::gauge --json '{"name":"temperature","value":72.5}'

# Scrape metrics:
curl http://127.0.0.1:3111/metrics
```

## Switch

```sh
./switch 38
iii compose --up
```
