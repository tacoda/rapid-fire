# rapid-fire — 135 iii apps in one repo

A rapid-fire tour of what you can build on [iii](https://iii.dev) — the
process communication engine. One repo, 135 swappable profiles, each showing
a different architectural shape. Switch between them with a single command.

> **iii 0.28.1** · Uses the **observer API** (0.26+) — `worker.observe()`
> replaces the deprecated trigger system. `worker.call()` replaces
> `worker.trigger()`.

## Content structure

The spine of the whole repo — four lines plus cross-cutting practices, each mapped to a part:

| Line | What it covers | Profiles | Part |
|---|---|---|---|
| **Use** | Run any app on iii — primitives, data, agentic, automation, infra patterns, console app, IDE, protocols, architecture, distributed | 1–60 | 1 |
| **Build on top** | Security, integrations, production agentic services, data platform, every language, your own SDK | 61–111 | 2 |
| **Share** | Publish workers/kits/executables to the registry; contribute to iii open source | 112, 119, 120, 127 + contributing section | 3 |
| **Host & deliver** | Self-host on a VPS, deploy strategies, iii cloud (auth / deploy / rollback / envs), CI delivery pipeline | 44 (intro), 116, 117, 121–124 | 1 & 3 |
| **Observation & learnings** | Any data that can change a future decision about the product or platform — logs, traces, metrics, events, evals, agent logs, audit trails — plus the feedback loops that act on it | 20, 38, 41–43, 85, 112, 118, 119, 129, 81, 88–90, 108 | 1–3 |
| **Practices** | Cross-cutting practices woven through every part — see the practices table below | 14, 23, 29–31, 36, 54, 58–64, 70, 112–113, 128, 129 | 1–3 |


### Cross-cutting practices (woven through every part, not a single section)

| Practice | What it means on iii | Profiles | Parts |
|---|---|---|---|
| **Observation / data-gathering** | Rule of thumb: *if a datum can inform a future decision about the product or platform, capture it* — logs, traces, metrics, events, evals, agent logs, audit trails, live console | 20, 38, 41–43, 85, 112, 118, 119, 129 | 1–3 |
| **Analytics & learnings** | events → metrics → evals → promote the best config (feedback loop that acts on observed data) | 20, 38, 81, 88–90, 108, 129 | 1–3 |
| **Testing & verification** | assert on functions, state, HTTP routes; suites in CI | 128, 14 | woven from 1 |
| **Security & access** | authn, RBAC, secrets, input validation, sandboxing | 61–64, 23, 83 | 2 |
| **Resilience & reliability** | rate limit, cache, circuit breaker, bulkhead, health, graceful shutdown, timeouts, idempotency | 29–31, 54, 58–60, 115 | 1–2 |
| **Compliance, regulations & policy** | immutable audit log, retention, tenancy + policy-as-code with evidence-backed reports (HIPAA, SOC 2, PCI-DSS, SOX, GDPR…) | 112, 70, 113, 130 | 3 |
| **Cost management** | track and budget LLM/agent spend | 81 | 2 |
| **Configuration & flags** | feature flags, env-based config per environment | 36, 124 | 1, 3 |
| **Incident response** | detect → alert → remediate → postmortem | 23, 118 | 1–2 |
| **Release & deployment** | rolling/blue-green/canary/A-B, targets local/VPS/cloud, CI delivery | 116, 117, 121–124 | 3 |
| **Documentation** | every profile is a README; docs are a first-class artifact | all 129 | 1–3 |

- **Part 1 — Use iii** (profiles 1–60): foundations, data, agentic, automation, infrastructure patterns, **the iii console app (42)**, IDE, distributed (44), protocols, architecture, security.
- **Part 2 — Build on iii** (profiles 61–111): security (61–64), production integrations (71–75), production agentic services (76–85), data platform (86–90), **every language** (91–111 incl. the Ruby SDK), business workflows (106–108). (Kept long on purpose — this is the bulk of the book.)
- **Part 3 — Share, host & deliver** (profiles 112–135): SaaS/compliance patterns (112–115), deploy strategies (116) and deploy targets — self-host on a VPS vs iii cloud (117), alerting & monitoring kit (118–119), publishing artifacts + contributing (112/119/120/127), **iii cloud deep dive** (121 auth, 122 deploy & CI delivery, 123 rollback, 124 environments), iii products — browser SDK (125), agent kits (126), registry (127) — cross-cutting practices capstone: testing (128), observation/analytics & learnings (129), standards & regulations (130), web stack: static assets, Postgres, Redis, CDN/edge, OAuth/CORS (131–135).
- **Book** (hands-on-iii): parts 1 + 2 + 3 together — all 135 profiles, nothing additional.


## Why iii is a platform engine

iii is not just a message bus — it is an **extensible platform engine**. Every part of
your business platform can be a iii worker:

- **API layer** — the http worker serves REST/GraphQL/gRPC/WebSocket/SSE (profiles 3, 46–49)
- **Auth & security** — authentication, RBAC, OAuth2, secrets, validation (61–64, 94)
- **Data** — state worker, event sourcing, CDC, data lake, time-series, geospatial, vector search (2, 7, 86–90, 95–96)
- **Async work** — durable queues with retries and DLQ (4, 9, 40)
- **Scheduling** — cron worker (5, 32)
- **Agents** — harness, multi-agent, RAG, evals, guardrails, orchestration (11–27, 65–68, 76–85)
- **Integrations** — Slack, Stripe, Twilio, GitHub, Shopify, WhatsApp, Jira (71–75)
- **Observability** — logs, metrics, traces, console app (38, 41–42, 85)
- **Deployment** — rolling, blue-green, canary, A/B (116); local / VPS / cloud targets (44, 117, 121–124)
- **Deployment** — local engine, self-hosted VPS (44, 117), or iii cloud (117, 121–124)
- **Any language** — Python, TS, Rust, Go, JVM, BEAM, .NET, C, Ruby, COBOL, EVM… via SDK or Docker (91–111)

Docker + shell = unbounded. If you can run it in a container or a shell, it's a iii worker.
**Your whole platform on one engine — one bus, one state, one console, one cloud.**

iii's own tagline: *"More application. Less infrastructure."*

## Video script site (Hugo)

The teleprompter/script page exists in two forms:

- **`script.html`** — single self-contained file (no build step): open it in a browser.
- **`site/`** — the same content as a Hugo site (per-scene pages, part indexes, prev/next nav):

```sh
python3 site/generate.py        # regenerate site/content from profiles/
hugo server -s site             # dev server
hugo -s site                   # build to site/public
```

`site/generate.py` is the source of truth for acts and part boundaries; it reads
every profile's README. Regenerate both after adding/changing profiles:
`python3 site/generate.py && hugo -s site && python3 /tmp/rebuild_html.py` (or copy the generator logic).

## Quick start

```sh
# One-time setup (creates Python venv with iii-sdk)
./setup

# List all profiles
./switch list

# Switch to a profile (by number or name)
./switch 1          # echo — the smallest possible app
./switch web-api    # or by name
./switch 40         # webhook-dispatcher — reliable webhook delivery
./switch 45         # polyglot — best language for each job

# Start the engine (in your terminal, so you can see the output)
iii compose --up

# In another terminal, call functions
iii call echo::hello --json '{"name":"world"}'
```

## The 135 profiles

### Act 1 — Foundations (the primitives)

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 1 | `echo` | One worker, one function. Hello world. | custom |
| 2 | `crud` | Persistent data with the state worker | state + custom |
| 3 | `web-api` | HTTP endpoints from functions | http + state + custom |
| 4 | `queue` | Async work with retries and DLQ | queue + custom |
| 5 | `cron` | Scheduled execution | cron + state + custom |

### Act 2 — Data & integration patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 6 | `etl-pipeline` | Fetch → transform → store | scrapling + fp + state + cron |
| 7 | `event-sourcing` | Append-only log + projections | iii-stream + state + custom |
| 8 | `file-watcher` | Function-based events (0.26+ pattern) | state + custom |
| 9 | `webhook-receiver` | HTTP in → queue → async process | http + queue + state + custom |
| 10 | `realtime-dashboard` | Live updates via state observers | stream + state + http + custom |

### Act 3 — Agentic foundations

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 11 | `harness` | Basic agent turn (LLM in the loop) | harness + session-manager + llm-router + provider |
| 12 | `agentic-queue` | Human-in-the-loop agent work | queue + harness + approval-gate + shell |
| 13 | `rag-pipeline` | Agents with knowledge (RAG) | document + fp + state + harness |

### Act 4 — Automation & workflows

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 14 | `ci-pipeline` | Build → test → deploy (deterministic) | queue + shell + state + custom |
| 15 | `workflow-engine` | Saga pattern with compensation | queue + state + custom |
| 16 | `factory` | Full agentic CI/CD | queue + harness + github + worktree + approval-gate |
| 17 | `full-stack` | Every primitive on one bus | http + queue + state + stream + cron + harness + shell + fp + console |

### Act 5 — Production agentic patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 18 | `multi-agent` | Supervisor spawns sub-agents (`harness::spawn`) | harness + shell + state + custom |
| 19 | `code-review-bot` | Automated PR reviews via webhooks | http + queue + github + harness + approval-gate |
| 20 | `agent-evals` | Agent quality testing & regression | harness + state + custom |
| 21 | `agent-memory` | Cross-session personalization | memory + harness + custom |
| 22 | `sandboxed-agent` | Safe code execution in microVMs | harness + shell + iii-sandbox |
| 23 | `incident-response` | Automated ops: detect → investigate → approve | cron + shell + harness + approval-gate |
| 24 | `content-moderation` | AI-moderated content pipeline | http + queue + harness + approval-gate |
| 25 | `agentic-search` | Autonomous web research | scrapling + fp + harness + custom |
| 26 | `doc-processor` | AI document understanding | http + queue + document + pdf + harness |
| 27 | `code-migrator` | Automated refactoring with PRs | worktree + shell + github + harness + approval-gate |

### Act 6 — Infrastructure & integration patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 28 | `pub-sub-broadcast` | Observers as pub/sub — one event, many subscribers | state + custom |
| 29 | `rate-limiter` | Token bucket rate limiting backed by state | http + state + custom |
| 30 | `cache-aside` | Cache-aside pattern with TTL | http + state + custom |
| 31 | `circuit-breaker` | Resilience pattern with failure tracking | http + state + custom |
| 32 | `batch-processor` | Scheduled batch jobs (cron + state) | cron + state + custom |
| 33 | `notification-fanout` | One event → multiple notification channels | state + custom |
| 34 | `data-sync` | Bi-directional data sync via state observers | state + custom |
| 35 | `api-gateway` | Path-based routing to multiple backends | http + state + custom |
| 36 | `feature-flags` | Runtime feature toggling with percentage rollouts | http + state + custom |
| 37 | `search-indexer` | Inverted index search with fp + state + http | fp + state + http + custom |
| 38 | `metrics-aggregator` | Counters, gauges, aggregation, /metrics endpoint | state + cron + http + custom |
| 39 | `file-processor` | Directory watcher + queue-based file pipeline | state + queue + custom |
| 40 | `webhook-dispatcher` | Reliable outbound webhook delivery with retries | queue + state + http + custom |

### Act 7 — Observability, tooling & advanced patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 41 | `logs` | Centralized log aggregation via pub-sub | queue + state + custom |
| 42 | `console` | iii console for monitoring and debugging | console + state + queue + cron + http + custom |
| 43 | `ide` | Agentic development environment (ADE) | state + queue + shell + http + llm-router + custom |
| 44 | `distributed` | Cross-server function calls via gateway pattern | state + http + custom (multi-engine) |
| 45 | `polyglot` | Best language for each job — Python, TS, Rust, Go, Shell | state + queue + http + custom |

### Act 8 — Service & protocol types

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 46 | `websocket-server` | Bidirectional real-time via WebSocket | state + http + custom |
| 47 | `graphql-api` | GraphQL query language endpoint | state + http + custom |
| 48 | `grpc-service` | gRPC patterns: unary, streaming, bidi | state + http + custom |
| 49 | `sse-stream` | Server-Sent Events — one-way server push | state + http + cron + custom |
| 50 | `email-service` | SMTP send + IMAP receive patterns | state + queue + http + custom |
| 51 | `object-storage` | S3-compatible storage with presigned URLs | state + http + queue + custom |

### Act 9 — Architectural patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 52 | `cqrs` | Command Query Responsibility Segregation | state + queue + http + custom |
| 53 | `transactional-outbox` | Reliable event publishing with transactions | state + queue + http + custom |
| 54 | `idempotency-keys` | Prevent duplicate processing on retries | state + http + queue + custom |
| 55 | `distributed-locking` | Leader election, mutual exclusion | state + http + custom |
| 56 | `backend-for-frontend` | Tailored API per client type | state + http + custom |
| 57 | `strangler-fig` | Incremental legacy migration | state + http + queue + custom |
| 58 | `health-checks` | Liveness, readiness, startup probes | state + http + custom |
| 59 | `graceful-shutdown` | Drain connections, finish in-flight work | state + http + queue + custom |
| 60 | `bulkhead` | Resource isolation — failure containment | state + http + queue + custom |

### Act 10 — Security patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 61 | `authentication` | API key + JWT validation | state + http + custom |
| 62 | `rbac` | Role-based access control | state + http + custom |
| 63 | `secrets-management` | Encrypted storage, rotation, audit | state + http + custom |
| 64 | `input-validation` | Schema validation + sanitization | state + http + custom |

### Act 11 — Advanced agentic patterns

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 65 | `tool-use` | LLM function calling / tool use | state + http + queue + custom |
| 66 | `self-correction` | Agent reviews and improves its output | state + http + queue + custom |
| 67 | `multi-modal` | Image, audio, document processing | state + http + queue + custom |
| 68 | `agent-to-agent` | Agents calling other agents directly | state + http + queue + custom |

### Act 12 — Data lifecycle

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 69 | `database-migrations` | Schema versioning, expand/contract | state + http + cron + custom |
| 70 | `data-retention` | TTL, archival, compliance cleanup | state + http + cron + custom |

### Act 13 — Production integrations

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 71 | `slack-bot` | Slack slash commands, events, interactive | state + http + queue + custom |
| 72 | `stripe-payments` | Payment processing with webhooks | state + http + queue + custom |
| 73 | `twilio-sms` | SMS and voice calls | state + http + custom |
| 74 | `github-integration` | GitHub issues, PRs, webhooks | state + http + queue + custom |
| 75 | `shopify-store` | E-commerce: products, orders | state + http + queue + custom |

### Act 14 — Production agentic services

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 76 | `agent-orchestrator` | Multi-agent workflow coordination | state + queue + http + custom |
| 77 | `agent-supervisor` | Supervisor spawns and monitors sub-agents | state + queue + http + custom |
| 78 | `agent-pipeline` | Sequential agent stages with state passing | state + queue + http + custom |
| 79 | `agent-memory-longterm` | Persistent memory across sessions | state + queue + http + custom |
| 80 | `agent-guardrails` | Input/output validation, PII detection, rate limits | state + http + queue + custom |
| 81 | `agent-cost-tracking` | Token usage and cost monitoring per agent | state + http + queue + custom |
| 82 | `agent-human-handoff` | Agent escalates to human when uncertain | state + queue + http + custom |
| 83 | `agent-sandbox` | Safe execution of agent-generated code | state + http + queue + custom |
| 84 | `agent-debate` | Multi-agent debate for answer quality | state + queue + http + custom |
| 85 | `production-monitoring` | Logs + metrics + traces + alerts | state + http + cron + queue + custom |

### Act 15 — Data platform

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 86 | `event-driven-arch` | Everything is an event | state + queue + http + custom |
| 87 | `change-data-capture` | Stream DB changes as events | state + queue + http + cron + custom |
| 88 | `data-lake` | Raw storage with schema-on-read | state + queue + http + custom |
| 89 | `feature-store` | ML features: online and offline | state + http + queue + custom |
| 90 | `model-registry` | Version and manage ML models | state + http + custom |

### Act 16 — Polyglot & platform engine (the capstone)

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 91 | `rust-worker` | Rust via iii-sdk crate | state + http + rust |
| 92 | `go-worker` | Go via iii-sdk Go module | state + http + go |
| 93 | `typescript-worker` | TypeScript via iii npm SDK | state + http + node |
| 94 | `python-worker-sdk` | Reference Python SDK patterns | state + http + python |
| 95 | `blood-shell` | Blood esoteric language via shell — proves unbounded | state + http + shell |
| 96 | `haskell-shell` | Haskell via compiled binary/shell | state + http + shell |
| 97 | `docker-worker` | ANY language via Docker container | state + http + docker |
| 98 | `ffi-rust` | C libraries from Rust via FFI | state + http + rust/c |
| 99 | `c-extension-python` | CPython C extension compiled at build | state + http + c |
| 100 | `platform-engine` | **iii as a platform engine — your whole stack on one bus** | state + queue + http + cron + custom |

> **iii is a platform framework.** Every service in your platform is just a
> iii worker. Docker + shell means it's unbounded — any language, any runtime,
> any dependency. Profile 100 proves it: your entire platform on one engine.

### Act 17 — Languages, business workflows & the SDK

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 100 | `platform-engine` | **iii as a platform engine — your whole stack on one bus** | state + queue + http + cron + custom |
| 101 | `cobol-worker` | COBOL via shell — even 1959 languages work | state + http + shell |
| 102 | `java-worker` | JVM umbrella — Java, Kotlin, Scala, Clojure, Groovy | state + http + JVM |
| 103 | `elixir-worker` | BEAM + OTP — Elixir, Erlang, Gleam, LFE | state + http + BEAM |
| 104 | `csharp-dotnet` | .NET 8 umbrella — C#, F#, VB.NET via Docker | state + http + .NET |
| 105 | `evm-solidity` | EVM chains — Solidity, Vyper via Docker | state + http + EVM |
| 106 | `internal-workflows` | Employee workflows: onboarding, approvals, IT tickets | state + queue + http + custom |
| 107 | `customer-facing` | Customer workflows: signup, support, orders, subscriptions | state + queue + http + custom |
| 108 | `business-metrics` | KPIs: revenue, churn, NPS, funnels, dashboards | state + queue + http + custom |
| 109 | `c-worker` | C via compiled binary or FFI | state + http + C |
| 110 | `ruby-worker` | Ruby via gem, shell, or Docker (Rails ecosystem) | state + http + Ruby |
| 111 | `ruby-sdk` | Build your own SDK in Ruby — gemspec, wire protocol, demo worker | state + queue + http + ruby |

> **The proof is complete.** If you can run it in a shell or a Docker container,
> it can be a iii worker. Python, TypeScript, Rust, Go, Haskell, Blood, COBOL,
> Java/JVM, Elixir/BEAM+OTP, C#/.NET, EVM/Solidity — all on one engine.
> iii is an extensible platform engine: your whole platform on one bus.

### Act 18 — Compliance, SaaS & deployment

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 112 | `audit-log` | Immutable action log for SOX/GDPR/HIPAA | state + queue + http + custom |
| 113 | `multi-tenancy` | Tenant isolation for SaaS platforms | state + queue + http + custom |
| 114 | `structured-output` | LLM JSON mode with schema validation | state + queue + http + custom |
| 115 | `timeout-fallback` | Degrade gracefully when deps are slow | state + queue + http + custom |
| 116 | `rolling-deploy` | Deploy strategies: rolling, blue-green, canary, A/B | state + queue + http + custom |
| 117 | `iii-cloud` | Deploy targets: self-host on a VPS or deploy to iii cloud from the CLI | state + queue + http + custom |
| 118 | `alerting` | PagerDuty-style alert routing and on-call | state + queue + http + custom |

### Act 19 — Publishing artifacts: worker, kit, executable

iii has three publishable artifact types. Publish each to your team registry:

| Artifact | Profile | Build | Publish | Consume |
|---|---|---|---|---|
| **Worker** | 112 `audit-log` | `iii build` | `iii build --publish` → `package://team/audit-log:0.1.0` | `worker: package://team/audit-log` |
| **Kit** | 119 `monitoring-kit` | `iii build` (packs all `path://` containers) | `iii build --publish` → `package://team/monitoring-kit:1.0.0` | `worker: package://team/monitoring-kit` |
| **Executable** | 120 `standalone-executable` | `iii build --target aarch64-apple-darwin` (Rust/Go → binary) | `iii build --publish --target <triple>` | download binary, run standalone or with `III_URL` |

Auth: `iii registry login` (or `REGISTRY_API_KEY` / `III_TOKEN` / `iii cloud login`).
Consumers: `iii compose build` downloads private packages using the saved registry token.

| # | Profile | What it proves | Workers |
|---|---|---|---|
| 112 | `audit-log` | Publish a custom worker: iii build → registry → package:// | state + queue + http + custom |
| 119 | `monitoring-kit` | Publish a KIT: bundle of workers as one package:// unit | state + queue + http + 3 custom |
| 120 | `standalone-executable` | Publish an EXECUTABLE: compiled binary, standalone or engine mode | rust binary |

### Contributing & sharing with iii (end of part 2)

There are two ways to share your work with iii — both covered in part 2:

**1. Publish your artifacts to the registry** (workers.iii.dev) — profiles 112, 119, 120, 127

```bash
# Sign in with GitHub at iii.dev/registry/sign-in, create an org, generate an API key
iii registry login            # saves REGISTRY_API_KEY / III_TOKEN
iii build --publish           # -> package://your-org/your-worker:0.1.0
```

- Published artifacts are **immutable**: the registry records SHA-256 digests and serves files from its CDN
- Three artifact types: **worker** (112 `audit-log`), **kit** (119 `monitoring-kit`), **executable** (120 `standalone-executable`)
- Consumers find and install them on workers.iii.dev or via the CLI (profile 127 `registry-browser`)
- Works for private team registries too — same flow, org-scoped `package://`

**2. Contribute to iii itself — it's open source**

| Repo | What lives there | How to contribute |
|---|---|---|
| `github.com/iii-hq/iii` | The engine core (Rust) | Issues, PRs, engine design discussions |
| `github.com/iii-hq/workers` | Official workers (http, state, queue…) + harness templates | PR new workers or improve existing ones — they ship on workers.iii.dev |
| iii.dev/docs + SDKs (Python/Node/Rust/Browser) | Docs and language SDKs | Doc PRs, SDK improvements, examples |

- Workflow: fork → branch → PR. The registry also lists community workers, so a merged worker or a published `package://` both end up discoverable on workers.iii.dev
- Publishing (channel 1) is for *your* apps; contributing (channel 2) is for improving *the platform* — this repo's 135 profiles are designed to generate exactly the feedback and examples that feed both

### Standards, regulations & policy compliance (part 3 — profile 130)

Regulations are **policies + rules + proof** — and the proof is data the platform
already collects. Observation feeds compliance: every control's evidence *is*
observed data (audit log 112, logs/traces/metrics 38/41–43/85/129, deploy
history 122–124). Profile **130 `compliance-standards`** implements the loop:
policy-as-code + checks + evidence-citing reports.

| Standard | iii controls | Proof |
|---|---|---|
| HIPAA | RBAC 61–62, secrets 63, retention 70, audit 112, TLS 117 | audit log + access logs |
| SOC 2 | monitoring 85/118/119, incident 23, deploys 116/122–124, access 61–63 | metrics/traces + audit + deploy history |
| PCI-DSS | Stripe tokenization 72, validation 64, tenancy 113, audit 112 | audit + payment logs |
| SOX | audit 112, change pipeline 116/122, RBAC 62 | audit + deploy history |
| GDPR/CCPA | retention 70, export 03/34, audit 112, incident 23/118 | audit + deletion records |
| ISO 27001 / FedRAMP | policy-as-code 130, observation 38–43/85/129 | compliance reports (130) |
| Company policy | cost caps 81, guardrails 80, CI-enforced rules 14/122, 130 | policy check reports |

Full regulation→control→proof map: `profiles/130-compliance-standards/README.md`.

### Act 20 — iii cloud deep dive

| # | Profile | What it proves |
|---|---|---|
| 121 | `cloud-auth` | iii cloud login, III_TOKEN, OIDC in CI, whoami |
| 122 | `cloud-deploy` | deploy folder or commit, .iiicloudignore, CI-built environments |
| 123 | `cloud-rollback` | rollback semantics — what is preserved vs reverted |
| 124 | `cloud-environments` | multi-environment, --env flag, machine groups, config versions |

### Act 21 — iii products: browser, kits, registry

| # | Profile | Product covered |
|---|---|---|
| 125 | `browser-sdk` | Browser worker (shared Chromium) + browser JS SDK |
| 126 | `agent-kits` | Agent kits from workers.iii.dev/registry/kits |
| 127 | `registry-browser` | Registry: workers.iii.dev — find/install/update workers, kits, executables |

### Act 22 — Cross-cutting practices (capstone)

| # | Profile | Practice proved |
|---|---|---|
| 128 | `testing` | Test functions, state, and HTTP routes; run suites (in CI: 14) |
| 129 | `analytics-learnings` | Observation/data-gathering + the eval → improve learnings loop |

### Act 23 — Standards, regulations & compliance

| # | Profile | What it proves |
|---|---|---|
| 130 | `compliance-standards` | Policy-as-code + evidence-backed compliance reports (HIPAA, SOC 2, PCI-DSS, SOX, GDPR, company policy) fed by the observation layer |

### Act 24 — Web stack technologies (servers, cache, database, edge, auth flows)

| # | Profile | Web technology covered |
|---|---|---|
| 131 | `static-assets` | Static file hosting + SPA fallback + hashed asset deploys |
| 132 | `postgres-sql` | Real Postgres via Docker — SQL CRUD + migrations over the wire |
| 133 | `redis-cache` | Real Redis via Docker — cache, pub-sub, fixed-window rate limiting |
| 134 | `cdn-edge` | CDN/edge: cache-aside, HIT/MISS, purge on deploy, stale-while-revalidate |
| 135 | `oauth-cors` | OAuth2 auth-code flow (mock provider) + CORS preflight/headers on the API |

Already covered elsewhere: REST 03, WebSocket 46, GraphQL 47, gRPC 48, SSE 49,
email 50, object storage 51, API gateway/LB 35 + 44, rate limiting 29,
cache-aside 30, search 37, uploads/doc processing 26/39, scraping (scrapling), JWT 61.

## Verification

Every profile is verified two ways:

```sh
# 1. Static: all worker code parses, all compose path:// workers exist,
#    no deprecated trigger API, every README-referenced function is registered
for f in $(find profiles -name main.py); do python3 -c "import ast; ast.parse(open('$f').read())"; done

# 2. Live: boot the real engine (iii 0.28.1) per profile and count registered functions
./test_profiles.sh START END WAIT   # e.g. ./test_profiles.sh 1 10 10
```

**Final pass: all 135 profiles PASS live on iii 0.28.1** (`./test_profiles.sh` over
1–130 in batches, plus 131–135 individually; every initially-failing profile
was fixed and retested to PASS — see git log). Static checks: all `main.py` files
parse, all `path://` worker dirs exist, no duplicate compose keys, zero uses of
the deprecated trigger API (observer API only, iii 0.26+), every README-referenced
function is registered in code.

Fixes made during verification:

- `http` worker pinned to `0.19.1` in 88 profiles — that version is no longer published; bumped all to `0.23.2` (fixed 51, 62, 65, 86, 89)
- **22-sandboxed-agent** had a duplicate `engine:` key (invalid compose YAML) — fixed
- **120-standalone-executable** had a Rust format-string compile error — fixed; binary builds and runs in standalone and engine modes
- `switch` now also copies `src/`, `target/`, `Cargo.toml` etc. (build files); test runner got a second readiness round for slow builds

## Known gaps / notes (by design, not bugs)

- **120** needs a Rust toolchain to *rebuild* the binary (`cargo build --release`); **111** needs `ruby` + `gem build`. **132/133** need Docker (postgres/redis images).
- **121–124 (iii cloud)** demonstrate the CLI flows locally; real deploys need an iii cloud account / `III_TOKEN`.
- Cloud/VPS profiles (117, 121–124) are runbooks — their live part is the local engine plus the documented CLI commands.
- Docker-based sandbox profiles (22, 83) need Docker and up to ~90s startup; the test runner's second readiness round covers this.
- Engine readiness can lag when many profiles boot back-to-back in tests; the runner retries before failing.

## The observer API (iii 0.26+)

All profiles use the **observer API** introduced in iii 0.26.0, which
replaced the deprecated trigger system:

```python
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="my-worker"))

# Register a function
worker.register_function("my::handler", my_handler)

# Observe an event source (replaces old registerTrigger)
worker.observe(
    {"function_id": "http::on-request", "args": {"method": "GET", "path": "/api"}},
    "my::handler",
)

# Call a function (replaces old worker.trigger)
result = worker.call({"function_id": "state::get", "payload": {"scope": "s", "key": "k"}})

# Fire-and-forget
worker.call({"function_id": "my::event", "payload": {...}, "action": CallAction.Void()})
```

### Observer source mapping (old trigger → new observer)

| Old trigger | New observer source |
|---|---|
| `{"function_id": "http", "args": {"api_path": "/x", "http_method": "GET"}}` | `{"function_id": "http::on-request", "args": {"method": "GET", "path": "/x"}}` |
| `{"function_id": "cron", "args": {"expression": "..."}}` | `{"function_id": "cron::on-tick", "args": {"expression": "..."}}` |
| `{"function_id": "durable:subscriber", "args": {"queue": "tasks"}}` | `{"function_id": "queue::on-message", "args": {"topic": "tasks"}}` |
| `{"function_id": "state", "args": {"scope": "s"}}` | `{"function_id": "state::on-changed", "args": {"scope": "s"}}` |
| `register_trigger_type(...)` | Register a function, call it to emit, observe it to react |

### Video series format

Each profile is designed as a standalone video episode. The `script.html`
file provides a teleprompter-style script for recording. Each profile's
README includes setup, demo commands, and talking points.

## Requirements

- iii 0.28.1+ (`iii update self`)
- Python 3.11+ (for custom workers)
- An LLM provider API key for agentic profiles (11-13, 16-27)
- A GitHub token for profiles 16, 19, 27

## LLM Provider Setup

All agentic profiles default to **Mistral** (`provider-mistral`). The API
key lives in a single root-level `.env.models` file — shared across all
profiles, never overwritten by `switch`.

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY=your-key-here
```

### Swapping providers

Change two things: (1) `III_ROUTER_DEFAULT_PROVIDER` and
`III_ROUTER_DEFAULT_MODEL` in `.env.models`, and (2) the provider worker
in the profile's `worker-compose.yaml`.

Available: `provider-mistral`, `provider-anthropic`, `provider-openai`,
`provider-openai-codex`, `provider-xai`, `provider-openrouter`,
`provider-deepseek`.

## How it works

```
rapid-fire/
├── switch              # Profile switcher (stop → copy → print start cmd)
├── setup               # One-time: create .venv with iii-sdk
├── script.html         # Video teleprompter (iii.dev design system)
├── .env.models.template # Provider config template (committed)
├── .env.models         # Your API keys (gitignored, shared across profiles)
├── worker-compose.yaml # Active profile's compose file (overwritten on switch)
├── workers/            # Active profile's custom workers (overwritten on switch)
├── .active-profile     # Tracks which profile is running
├── profiles/
│   ├── 01-echo/
│   │   ├── README.md           # Full documentation
│   │   ├── worker-compose.yaml # Worker definitions
│   │   └── workers/
│   │       └── echo/
│   │           ├── main.py     # Custom worker code (observer API)
│   │           └── requirements.txt
│   ├── 02-crud/
│   └── ... (135 total)
└── README.md           # This file
```

Each profile is self-contained. The `switch` script:
1. Stops the running engine (`iii kill --port 49134`)
2. Copies the profile's `worker-compose.yaml` to the root
3. Copies the profile's `workers/` to the root
4. Copies profile-specific `.env` / `.env.forge` files
5. **Preserves** your root-level `.env.models` (never overwritten)
6. Fixes run script paths to use the shared `.venv`
7. Prints `iii compose --up` as the next step

## Adding your own profile

```sh
mkdir -p profiles/41-my-app/workers/my-worker
# Write worker-compose.yaml, main.py (using observer API), requirements.txt
./switch list    # your profile appears automatically
./switch 41      # switch to it
```
