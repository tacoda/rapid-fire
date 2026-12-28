# 45 — Polyglot: Best Language for Each Job

iii is **language-agnostic**. Workers communicate via WebSocket + JSON, so any language that can speak WebSocket can be a iii worker. This profile demonstrates the polyglot pattern: using the best language for each job, coordinated through iii.

## Supported Languages

| Language | SDK | Best For |
|---|---|---|
| **Python** | `iii-sdk` (pip) | Data processing, orchestration, ML/AI, glue code |
| **TypeScript** | `iii` (npm) or raw WebSocket | API layer, async I/O, web handlers, real-time |
| **Rust** | `iii-sdk` (cargo) | Performance-critical compute, CLI tools, systems |
| **Go** | `iii-sdk` (go get) | Concurrent services, network servers, DevOps |
| **Shell** | `iii` CLI or raw WebSocket | System operations, file management, glue scripts |
| **Docker** | Any — container exposes WebSocket | Legacy apps, specialized runtimes, isolation |

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  iii engine                      │
│                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Python   │  │TypeScript│  │  Rust    │  ...  │
│  │ worker   │  │ worker   │  │ worker   │       │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘       │
│       │             │             │              │
│       └─────────────┼─────────────┘              │
│                     │                            │
│              ┌──────▼──────┐                     │
│              │    state    │                     │
│              │   (shared)  │                     │
│              └─────────────┘                     │
└─────────────────────────────────────────────────┘
```

All workers share state through the state worker. Each language does what it's best at.

## Try it

```bash
./switch 45
iii compose --up

# List supported languages
iii call poly::languages --json '{}'

# Process data with Python
iii call poly::process --json '{"data":["hello","world"]}'

# Run full polyglot demo (simulates multiple language workers)
iii call poly::demo --json '{"data":["foo","bar","baz"]}'

# Aggregate results from all language workers
iii call poly::aggregate --json '{}'

# Check status
iii call poly::status --json '{}'
```

## Adding a Worker in Another Language

### TypeScript/Node
```javascript
import { registerWorker, InitOptions } from "iii";
const worker = await registerWorker(process.env.III_URL,
  new InitOptions({ workerName: "ts" }));
worker.registerFunction("ts::handle", async (payload) => {
  return { language: "typescript", data: payload };
});
```

### Rust
```rust
use iii_sdk::{register_worker, InitOptions};
#[tokio::main]
async fn main() {
    let worker = register_worker(
        &std::env::var("III_URL").unwrap(),
        InitOptions::new("rs")
    ).await?;
    worker.register_function("rs::compute", |payload| {
        // Performance-critical computation
    }).await?;
}
```

### Shell
```bash
#!/usr/bin/env bash
# Use iii CLI to call functions, or raw WebSocket for registering
iii call my_function --json '{"key":"value"}'
```

### Docker
Any Docker image that exposes a WebSocket endpoint speaking the iii protocol.
