# 119 — Kit: Package Multiple Workers as One Unit

A **kit** bundles related workers + config into one publishable artifact.
Consumers install the whole kit with one `package://` reference.

## What's in this kit

- `metrics_collector` — collects metrics
- `log_collector` — collects logs
- `alert_router` — routes alerts

## Publish the kit

```bash
iii build              # pack all path:// containers → .iii/build/*.tar.gz
iii registry login
iii build --publish    # → package://yourteam/monitoring-kit:1.0.0
```

## Consume the kit

```yaml
containers:
  monitoring:
    worker: package://yourteam/monitoring-kit
    version: "1.0.0"
```

```bash
iii compose build      # downloads and unpacks the kit
iii compose --up       # starts all kit workers
```

## Try locally

```bash
./switch 119
iii compose --up
curl -X POST http://127.0.0.1:3111/metrics_collector -d '{"cpu": 45}' -H 'Content-Type: application/json'
```
