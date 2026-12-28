# 120 — Executable: Standalone Binary from a Worker

An **executable** is a worker compiled to a standalone binary. Runs with or
without an engine — connects when `III_URL` is set, runs standalone otherwise.

## Build the binary

```bash
iii build --target aarch64-apple-darwin    # macOS ARM
iii build --target x86_64-unknown-linux-gnu # Linux x64
iii build --publish --target aarch64-apple-darwin   # publish to registry
# → .iii/build/standalone-executable-aarch64-apple-darwin.tar.gz
```

## Run it

```bash
# Standalone mode (no engine):
./standalone-executable
# → {"mode":"standalone","result":"ok"}

# Engine mode:
III_URL=ws://127.0.0.1:49134 ./standalone-executable
```

## The pattern

Same worker code, two modes:
- `III_URL` set → connects to engine, registers functions, observes sources
- No `III_URL` → runs standalone, exits after local work

This is how you ship a CLI tool, a sidecar, or a daemon from the same codebase.
