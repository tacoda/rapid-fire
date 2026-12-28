# 32 — Scheduled batch processing

Collect items throughout the day, process them in batches on a schedule. Cron triggers the batch, queue handles individual items, state tracks progress.

## What this proves

Combining cron + queue + state for batch architectures. Items accumulate in state, cron triggers processing, results tracked per batch.

## Workers

- `cron` (package://) — batch schedule
- `state` (package://) — item accumulation + batch tracking
- `batch` (custom, path://) — batch logic

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 32
iii compose --up

# Add items to the batch:
iii call batch::add --json '{"item":"row_1"}'
iii call batch::add --json '{"item":"row_2"}'

# Wait for the cron trigger (every 30s) or trigger manually:
iii call batch::process --json '{}'

# Check batch status:
iii call state::list --json '{"scope":"batches"}'
```

## Switch

```sh
./switch 32
iii compose --up
```
