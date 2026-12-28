# 111 — Build Your Own SDK: Ruby SDK for iii

A complete Ruby SDK for the iii engine, **built from scratch in pure Ruby** (zero dependencies — just `socket` + `json` from stdlib). This is the capstone for the book chapter on building and publishing your own SDK.

## What it proves

- The iii wire protocol is simple enough to implement in any language in ~150 lines
- Ruby can be a first-class iii language (gem-installable SDK)
- How to publish an SDK as a gem (`gem build` + `gem push`)
- The protocol: hello → register → observe → call → invoke → result

## The wire protocol (6 message types)

```
Worker → Engine    {"type":"hello",     "worker_name":"ruby_demo"}
Engine → Worker    {"type":"welcome"}
Worker → Engine    {"type":"register",  "function_id":"ruby::greet", ...}
Worker → Engine    {"type":"observe",   "id":"...", "source":{...}, "target":{...}}
Engine → Worker    {"type":"observed",  "id":"..."}
Caller → Engine    {"type":"call",      "id":"...", "function_id":"...", "payload":{...}}
Engine → Worker    {"type":"invoke",    "call_id":"...", "function_id":"ruby::greet", "payload":{...}}
Worker → Engine    {"type":"result",    "call_id":"...", "payload":{...}}
Engine → Caller    {"type":"result",    "call_id":"...", "payload":{...}}
```

## Files

| File | Purpose |
|---|---|
| `lib/iii.rb` | The SDK — Worker class, FunctionRef, ObserverHandle, protocol |
| `lib/iii/version.rb` | Version constant |
| `iii-sdk-ruby.gemspec` | Gem specification for publishing to rubygems.org |
| `workers/demo/main.rb` | Demo worker using the SDK |
| `examples/quickstart.rb` | 10-line minimal worker |

## Publish as a gem

```bash
gem build iii-sdk-ruby.gemspec
gem push iii-sdk-ruby-0.1.0.gem
# Users then: gem install iii-sdk-ruby
```

## Try it

```bash
./switch 111
iii compose --up

# Call the Ruby worker
iii call ruby::greet --json '{"name":"from iii"}'
iii call ruby::increment --json '{}'

# Publish an event
iii call iii::durable::publish --json '{"topic":"ruby-events","data":{"kind":"test"}}'
```

## The pattern for any language

1. Open WebSocket to engine
2. Send `hello` with worker name
3. `register` functions with handlers
4. `observe` sources → route to handlers
5. `call` other functions (sync with promise/queue)
6. Handle `invoke` → run handler → send `result`

That's it. ~150 lines in any language with WebSocket + JSON.
