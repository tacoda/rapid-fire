#!/usr/bin/env python3
"""Generate the Hugo site content (site/content) from profiles/.

Run:  python3 site/generate.py     then:  hugo -s site
Also the source of truth for ACTS / course boundaries — keep in sync with
the single-file script.html generator.
"""
import os, re, shutil

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
PROFILES = os.path.join(BASE, "profiles")
CONTENT = os.path.join(BASE, "site", "content")

COURSE_1_END = 60
COURSE_2_END = 111
COURSE_3_END = 135

ACTS = [
    (1, 5, "Act 1 — Foundations", "The five primitives: echo, CRUD, web API, queue, cron."),
    (6, 10, "Act 2 — Data & Integration", "ETL, event sourcing, file watching, webhooks, real-time."),
    (11, 13, "Act 3 — Agentic Foundations", "Harness, agentic queue, RAG."),
    (14, 17, "Act 4 — Automation & Workflows", "CI pipeline, workflow engine, factory, full-stack."),
    (18, 27, "Act 5 — Production Agentic", "Multi-agent through code migrator."),
    (28, 40, "Act 6 — Infrastructure Patterns", "Pub-sub through webhook dispatcher."),
    (41, 45, "Act 7 — Observability & Tooling", "Logs, console, IDE, distributed, polyglot."),
    (46, 51, "Act 8 — Service & Protocol Types", "WebSocket, GraphQL, gRPC, SSE, email, object storage."),
    (52, 60, "Act 9 — Architectural Patterns", "CQRS through bulkhead."),
    (61, 64, "Act 10 — Security", "Auth, RBAC, secrets, validation."),
    (65, 68, "Act 11 — Advanced Agentic", "Tool use, self-correction, multi-modal, A2A."),
    (69, 70, "Act 12 — Data Lifecycle", "Migrations, retention."),
    (71, 75, "Act 13 — Production Integrations", "Slack, Stripe, Twilio, GitHub, Shopify."),
    (76, 85, "Act 14 — Production Agentic Services", "Orchestrator through monitoring."),
    (86, 90, "Act 15 — Data Platform", "EDA, CDC, lake, feature store, model registry."),
    (91, 100, "Act 16 — Polyglot & Platform Engine", "Language workers + platform engine capstone."),
    (101, 105, "Act 17a — Language Proof", "COBOL, JVM, BEAM+OTP, .NET, EVM."),
    (106, 108, "Act 17b — Business Workflows", "Internal, customer-facing, KPIs."),
    (109, 111, "Act 18 — C, Ruby & Your Own SDK", "C worker, Ruby worker, Ruby SDK from scratch."),
    (112, 120, "Act 19 — Compliance, SaaS & Publishing", "Audit log, tenancy, deploy strategies, targets, alerting, kit, executable, registry publishing."),
    (121, 124, "Act 20 — iii cloud deep dive", "Auth, CI delivery, rollback, environments."),
    (125, 127, "Act 21 — iii products", "Browser SDK, agent kits, registry."),
    (128, 129, "Act 22 — Cross-cutting practices (capstone)", "Testing and observation/learnings, woven through every part."),
    (130, 130, "Act 23 — Standards, regulations & compliance", "Policy-as-code + evidence-backed proof: HIPAA, SOC 2, PCI-DSS, SOX, GDPR, company policy."),
    (131, 135, "Act 24 — Web stack technologies", "Static assets/SPA, Postgres via Docker, Redis via Docker, CDN/edge, OAuth2 + CORS."),
]

PARTS = {
    1: ("part-1", "Part 1 — Use iii (1–60)", "Foundations, data, agentic, automation, infrastructure patterns, the iii console app (42), IDE, distributed, protocols, architecture, security."),
    2: ("part-2", "Part 2 — Build on iii (61–111)", "Security, production integrations, production agentic services, data platform, every language, your own SDK, business workflows."),
    3: ("part-3", "Part 3 — Share, host & deliver (112–135)", "Publish to the registry & contribute to iii open source, deploy strategies & targets (VPS self-host vs iii cloud), iii cloud deep dive (121–124), iii products (125–127), practices capstone (128–130), web stack (131–135). The book is exactly these three parts together."),
}

NOTES = {
    112: "**Contributing & sharing with iii (part 3 — share):** publish your artifacts to the registry (workers.iii.dev) — `iii registry login` (GitHub sign-in) → `iii build --publish` → `package://org/name:version`, immutable and SHA-256 verified (profiles 112 worker, 119 kit, 120 executable, 127 browse/install). Or contribute to iii itself — open source at `github.com/iii-hq/iii` (engine, Rust) and `github.com/iii-hq/workers` (official workers + harness): fork → PR.",
    135: "**Cross-cutting practices — woven through every part:** observation/data-gathering (any data that can inform a future product/platform decision: logs, traces, metrics, events, evals, agent logs, audit trails — 20, 38, 41–43, 85, 112, 118, 119, 129) → analytics & learnings (events → metrics → evals → promote the best config, 129). Also: testing (128, 14), security (61–64, 83), resilience (29–31, 54, 58–60, 115), compliance & regulations (112, 70, 113, 130), cost (81), config & flags (36, 124), incident response (23, 118), release & deployment (116, 117, 121–124), documentation (every profile README).",
}


def part_of(num):
    if num <= COURSE_1_END: return 1
    if num <= COURSE_2_END: return 2
    return 3


def act_of(num):
    for start, end, title, _ in ACTS:
        if start <= num <= end:
            return title
    return ""


def main():
    shutil.rmtree(os.path.join(CONTENT, "scenes"), ignore_errors=True)
    os.makedirs(os.path.join(CONTENT, "scenes"), exist_ok=True)
    for slug, _, _ in PARTS.values():
        os.makedirs(os.path.join(CONTENT, slug), exist_ok=True)

    profiles = sorted((d for d in os.listdir(PROFILES) if os.path.isdir(os.path.join(PROFILES, d))),
                      key=lambda d: int(d.split("-")[0]))
    count = 0
    for p in profiles:
        num = int(p.split("-")[0])
        name = p.split("-", 1)[1]
        desc = name
        rp = os.path.join(PROFILES, p, "README.md")
        if os.path.exists(rp):
            with open(rp) as f:
                for line in f:
                    if line.startswith("# "):
                        desc = line[2:].strip().split("—")[-1].strip()
                        break
        part = part_of(num)
        fm = (f"---\ntitle: \"{desc}\"\nnum: {num}\nprofile: \"{p}\"\n"
              f"part: {part}\nact: \"{act_of(num)}\"\nweight: {num}\n---\n\n")
        body = fm
        if num in NOTES:
            body += NOTES[num] + "\n\n"
        if num == COURSE_3_END:
            body += "**Part 3 ends — all %d profiles complete. Book: hands-on-iii = parts 1 + 2 + 3, nothing additional.**\n" % len(profiles)
        with open(os.path.join(CONTENT, "scenes", f"{num:03d}-{name}.md"), "w") as f:
            f.write(body)
        count += 1

    # part index pages
    for part, (slug, title, desc) in PARTS.items():
        end = {1: COURSE_1_END, 2: COURSE_2_END, 3: COURSE_3_END}[part]
        body = f"---\ntitle: \"{title}\"\ndescription: \"{desc}\"\n---\n\n"
        if part == 1:
            body += "**Part 1 — Use iii.** How to run any app on iii. ◉ ends at profile 60.\n\n"
        if part == 2:
            body += "**Part 2 — Build on iii.** ◉ Part 1 ends at 60 · this part runs 61–111 (kept long on purpose — the bulk of the book).\n\n"
        if part == 3:
            body += "**Part 3 — Share, host & deliver.** ◉ Part 2 ends at 111 · this part runs 112–135: publishing & contributing, VPS/cloud deploy, iii cloud deep dive, iii products, practices capstone, web stack.\n\n"
        with open(os.path.join(CONTENT, slug, "_index.md"), "w") as f:
            f.write(body)

    # home
    with open(os.path.join(CONTENT, "_index.md"), "w") as f:
        f.write(f"---\ntitle: \"rapid-fire — video script\"\n---\n\n{count} profiles · 3 parts · book = parts 1+2+3\n")

    print(f"generated {count} scene pages + 3 part pages + home")


if __name__ == "__main__":
    main()
