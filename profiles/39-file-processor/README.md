# 39 — Directory watcher with file processing pipeline

Watch a directory, process new files through a pipeline (validate → transform → store), move to done/ or error/. Combines file watching with queue-based processing.

## What this proves

Function-based events (fs::changed) trigger queue-based processing. Files move through states: pending → processing → done/error.

## Workers

- `state` (package://) — file tracking
- `queue` (package://) — processing queue
- `processor` (custom, path://) — watcher + pipeline

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 39
iii compose --up

# Drop a file in the watch directory:
mkdir -p data/incoming
echo '{"data":"test"}' > data/incoming/file1.json

# Watch it being processed:
iii call state::list --json '{"scope":"files"}'

# Check done directory:
ls data/done/
```

## Switch

```sh
./switch 39
iii compose --up
```
