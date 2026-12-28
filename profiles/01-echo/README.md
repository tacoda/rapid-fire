# 01 — One worker, one function

The smallest possible iii app. A single Python worker registers two functions on the bus. No packages, no triggers, no state.

## What this proves

That a worker is just a process with functions. The engine routes calls. No framework, no boilerplate.

## Workers

- `echo` (custom, path://) — registers `echo::hello` and `echo::add`

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 1
iii compose --up

# In another terminal:
iii call echo::hello --json '{"name":"world"}'
# → {"message":"Hello, world!","from":"echo worker"}

iii call echo::add --json '{"a":2,"b":3}'
# → {"result":5}
```

## Switch

```sh
./switch 01
iii compose --up
```
