# 111 — Build Your Own SDK: Idiomatic Ruby SDK for iii

A complete Ruby SDK built from scratch — **reads like English, writes like Ruby**. Pure stdlib (socket + json), zero dependencies. The capstone for the book chapter on building and publishing SDKs.

## The API reads like sentences

```ruby
worker = III.connect "ws://127.0.0.1:49134", as: "greeter"

worker.serve "greeter::hello" do |payload|           # when asked to hello…
  { message: "Hello, #{payload['name']}!" }
end

worker.listen_to "queue::on-message",                 # when a message arrives…
  { topic: "events" },
  then_call: "greeter::on_event"

worker.listen_to "http::on-request",                    # when a GET hits /ping…
  { method: "GET", path: "/ping" },
  then_call: "greeter::ping"

count = worker.ask "state::get", scope: "demo", key: "n"  # ask the state worker…
worker.tell "state::set", scope: "demo", key: "n", value: 42  # tell it to set…
worker.publish "events", kind: "user_signup", user_id: 42 # publish an event
```

## Method aliases (pick your favorite phrasing)

| Primary | Aliases |
|---|---|
| `serve` | `handle`, `define` |
| `listen_to` | `watch`, `when_event` |
| `ask` | `invoke`, `call` |
| `tell` | `notify`, `emit` |
| `publish` | — |

## Common workflows

See `examples/workflows.rb` for copy-paste patterns:

| # | Workflow | Key calls |
|---|---|---|
| 1 | Request/response function | `worker.serve "math::add" do ... end` |
| 2 | HTTP endpoint | `listen_to "http::on-request", { method:, path: }, then_call:` → `{ status_code:, body: }` |
| 3 | Pub/sub | `worker.publish "orders", ...` + `listen_to "queue::on-message", { topic: }, then_call:` |
| 4 | Shared state | `worker.ask "state::get", scope:, key:` / `worker.tell "state::set", ...` |
| 5 | Cron jobs | `listen_to "cron::on-tick", { expression: "*/30 * * * * *" }, then_call:` |
| 6 | Queue workflow (pipeline) | publish to next stage from each step |
| 7 | Fire-and-forget fanout | `worker.tell "email::send", ...` + `publish "analytics", ...` |
| 8 | Agentic (LLM + tools) | `worker.ask "llm-router::chat", messages: [...], timeout: 60` |

## The wire protocol underneath

Same six messages, now hidden behind English:

```
hello → welcome → register → observed → call → invoke → result
```

## Publish as a gem

```bash
gem build iii-sdk-ruby.gemspec
gem push iii-sdk-ruby-0.1.0.gem
# Users: gem install iii-sdk-ruby
```

## Files

| File | Purpose |
|---|---|
| `lib/iii.rb` | The SDK — `III.connect`, `serve`, `listen_to`, `ask`, `tell`, `publish` |
| `lib/iii/version.rb` | Version |
| `iii-sdk-ruby.gemspec` | Gem spec — zero runtime dependencies |
| `workers/demo/main.rb` | Full demo worker |
| `examples/quickstart.rb` | 10-line minimal worker |

## Try it

```bash
./switch 111
iii compose --up

iii call greeter::hello --json '{"name":"iii"}'
iii call greeter::count --json '{}'
curl http://127.0.0.1:3111/ping
iii call iii::durable::publish --json '{"topic":"events","data":{"kind":"test"}}'
```

## The pattern for any language

1. WebSocket connect → `hello`
2. `register` functions with handlers
3. `observe` sources → route to handlers
4. `call` functions (sync = promise + queue)
5. Handle `invoke` → run handler → `result`

~150 lines in any language with WebSocket + JSON.
