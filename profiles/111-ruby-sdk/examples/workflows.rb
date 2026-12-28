#!/usr/bin/env ruby
# frozen_string_literal: true

# examples/workflows.rb — common iii patterns, written in idiomatic Ruby.
#
# Each block is a self-contained workflow you can copy into your worker.

$LOAD_PATH.unshift File.expand_path("../lib", __dir__)
require "iii"

# ──────────────────────────────────────────────────────────────────────────
# 1. REQUEST / RESPONSE — a plain function other workers call
# ──────────────────────────────────────────────────────────────────────────
# worker.serve "math::add" do |payload|
#   { sum: payload["a"].to_i + payload["b"].to_i }
# end

# ──────────────────────────────────────────────────────────────────────────
# 2. HTTP ENDPOINT — listen for a route, respond with status + body
# ──────────────────────────────────────────────────────────────────────────
# worker.listen_to "http::on-request",
#   { method: "GET", path: "/api/status" },
#   then_call: "app::status"
# worker.serve "app::status" do |_request|
#   { status_code: 200, body: { ok: true, uptime: Process.clock_gettime(Process::CLOCK_MONOTONIC) } }
# end

# ──────────────────────────────────────────────────────────────────────────
# 3. PUB / SUB — publish events, consume them elsewhere
# ──────────────────────────────────────────────────────────────────────────
# # Publisher side:
# worker.publish "orders", id: "ord_42", total: 99.50, customer: "acme"
#
# # Subscriber side:
# worker.listen_to "queue::on-message",
#   { topic: "orders" },
#   then_call: "fulfillment::on_order"
# worker.serve "fulfillment::on_order" do |order|
#   puts "fulfilling #{order['id']}"
#   worker.publish "notifications", to: order["customer"], text: "Order shipped!"
#   { shipped: order["id"] }
# end

# ──────────────────────────────────────────────────────────────────────────
# 4. STATE — read and write shared state via the state worker
# ──────────────────────────────────────────────────────────────────────────
# worker.serve "counter::bump" do |_|
#   n = worker.ask("state::get", scope: "counters", key: "hits") || 0
#   worker.tell "state::set", scope: "counters", key: "hits", value: n + 1
#   { hits: n + 1 }
# end

# ──────────────────────────────────────────────────────────────────────────
# 5. CRON — scheduled tasks
# ──────────────────────────────────────────────────────────────────────────
# worker.listen_to "cron::on-tick",
#   { expression: "*/30 * * * * *" },   # every 30 seconds
#   then_call: "janitor::cleanup"
# worker.serve "janitor::cleanup" do |_tick|
#   # ... delete old rows, send report, etc.
#   { cleaned: true }
# end

# ──────────────────────────────────────────────────────────────────────────
# 6. WORKFLOW — chain steps through a queue, each step is a function
# ──────────────────────────────────────────────────────────────────────────
# worker.listen_to "queue::on-message", { topic: "pipeline" }, then_call: "pipe::step"
# worker.serve "pipe::step" do |task|
#   case task["stage"]
#   when "fetch"   then worker.publish "pipeline", **task, stage: "transform"
#   when "transform" then worker.publish "pipeline", **task, stage: "store"
#   when "store"
#     worker.tell "state::set", scope: "results", key: task["id"], value: task["data"]
#   end
#   { stage_done: task["stage"] }
# end

# ──────────────────────────────────────────────────────────────────────────
# 7. FIRE-AND-FORGET — tell, don't ask
# ──────────────────────────────────────────────────────────────────────────
# worker.serve "signup::on_user" do |user|
#   worker.tell "email::send", to: user["email"], template: "welcome"
#   worker.publish "analytics", event: "signup", user_id: user["id"]
#   worker.tell "crm::create_contact", **user
#   { queued: true }
# end

# ──────────────────────────────────────────────────────────────────────────
# 8. AGENTIC — an LLM-backed function that uses tools
# ──────────────────────────────────────────────────────────────────────────
# worker.serve "agent::answer" do |question|
#   reply = worker.ask "llm-router::chat",
#     messages: [
#       { role: "system", content: "You are helpful. Use tools when needed." },
#       { role: "user",   content: question["text"] }
#     ],
#     timeout: 60
#   { answer: reply["content"] }
# end

puts "workflows.rb — 8 common patterns. Uncomment and adapt for your worker."
