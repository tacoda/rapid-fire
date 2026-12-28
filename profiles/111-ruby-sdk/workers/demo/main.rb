#!/usr/bin/env ruby
# frozen_string_literal: true

# Demo worker built with the Ruby SDK (lib/iii.rb).
#
# Run: III_URL=ws://127.0.0.1:49134 ruby workers/demo/main.rb

$LOAD_PATH.unshift File.expand_path("../lib", __dir__)
require "iii"

worker = III.connect(ENV.fetch("III_URL", "ws://127.0.0.1:49134"), worker_name: "ruby_demo")

# Register a function
worker.register_function("ruby::greet") do |payload|
  name = payload["name"] || "World"
  { "message" => "Hello, #{name}!", "from" => "ruby", "version" => III::VERSION }
end

# Register another function that calls the state worker
worker.register_function("ruby::increment") do |payload|
  count = worker.call("state::get", { "scope" => "ruby", "key" => "counter" }) || 0
  count += 1
  worker.call("state::set", { "scope" => "ruby", "key" => "counter", "value" => count })
  { "counter" => count, "from" => "ruby" }
end

# Observe a queue topic
worker.observe(
  { "function_id" => "queue::on-message", "args" => { "topic" => "ruby-events" } },
  "ruby::handle_event",
  { id: "ruby-events-observer" }
).ready(timeout: 30)

worker.register_function("ruby::handle_event") do |event|
  puts "[ruby] received event: #{event.inspect}"
  { "ok" => true, "event" => event }
end

puts "ruby_demo worker: ruby::greet, ruby::increment, ruby::handle_event"
puts "SDK version: #{III::VERSION}"

# Block forever (the message loop runs in a background thread)
sleep
