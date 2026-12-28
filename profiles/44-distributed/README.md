# 44 — Distributed Gateway

A distributed system pattern where function calls are routed across multiple iii engines running on different servers.

## What it demonstrates

- **Multi-engine architecture** — workers connect to different iii engines via WebSocket URLs
- **Gateway pattern** — a single entry point routes calls to the appropriate server
- **Broadcast** — call a function on all servers simultaneously
- **Service discovery** — registry of known servers and their status
- **Cross-server calls** — worker B calls worker A's functions on a remote engine

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Server A   │     │  Server B   │     │   Gateway   │
│  engine A   │     │  engine B   │     │   engine G  │
│  worker_a   │     │  worker_b   │     │   gateway   │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           │
                    WebSocket connections
                           │
                  ┌────────▼────────┐
                  │  Function calls  │
                  │  route/broadcast │
                  └─────────────────┘
```

In this demo, all "servers" share the same engine (simulated). In production,
each server would have its own engine and the `REMOTE_ENGINES` env var would
point to `wss://remote-server:49134`.

## Try it

```bash
./switch 44
iii compose --up

# Route a call to server A
iii call gateway::route --json '{"server":"server-a","function_id":"worker_a::process","payload":{"data":"hello"}}'

# Route a call to server B
iii call gateway::route --json '{"server":"server-b","function_id":"worker_b::process","payload":{"data":"world"}}'

# Broadcast to all servers
iii call gateway::broadcast --json '{"function_id":"worker_a::status","payload":{}}'

# List all servers
iii call gateway::servers --json '{}'

# Worker B calling worker A remotely
iii call worker_b::call_remote --json '{"function_id":"worker_a::process","payload":{"data":"remote call"}}'
```

## Production deployment

```bash
# Server A
III_URL=ws://0.0.0.0:49134 iii compose --up

# Server B  
III_URL=ws://0.0.0.0:49134 REMOTE_ENGINE_URL=wss://server-a:49134 iii compose --up

# Gateway
REMOTE_ENGINES=wss://server-a:49134,wss://server-b:49134 iii compose --up
```
