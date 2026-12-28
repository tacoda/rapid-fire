#!/usr/bin/env ruby
# frozen_string_literal: true

# A worker that reads like a sentence.
#
# Run: III_URL=ws://127.0.0.1:49134 ruby workers/demo/main.rb

$LOAD_PATH.unshift File.expand_path("../lib", __dir__)
require "iii"

worker = III.connect ENV.fetch("III_URL", "ws://127.0.0.1:49134"), as: "greeter"

# When someone asks me to greet, say hello.
worker.serve "greeter::hello" do |payload|
  { message: "Hello, #{payload['name'] || 'World'}!", from: "ruby", sdk: III::VERSION }
end

# When someone asks me to count, count.
worker.serve "greeter::count" do |_payload|
  current = worker.ask("state::get", scope: "demo", key: "counter") || 0
  worker.tell "state::set", scope: "demo", key: "counter", value: current + 1
  { counter: current + 1, from: "ruby" }
end

# When a message arrives on the "events" topic, handle it.
worker.listen_to "queue::on-message", { topic: "events" }, then_call: "greeter::on_event"

# When an event comes in, log it.
worker.serve "greeter::on_event" do |event|
  puts "[greeter] got event: #{event.inspect}"
  { ok: true }
end

# When an HTTP GET hits /ping, pong.
worker.listen_to "http::on-request", { method: "GET", path: "/ping" }, then_call: "greeter::ping"

worker.serve "greeter::ping" do |_request|
  { status_code: 200, body: { pong: true, at: Time.now.utc.iso8601 } }
end

puts "greeter worker ready — serving hello, count, ping, and listening to events"
sleep
