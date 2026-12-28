#!/usr/bin/env ruby
# examples/quickstart.rb — 10-line iii worker in Ruby

require "iii"  # gem install iii-sdk-ruby

worker = III.connect(ENV["III_URL"], worker_name: "quickstart")

worker.register_function("quick::hello") do |payload|
  { "message" => "Hello from Ruby!", "input" => payload }
end

puts "quickstart worker running. Call: iii call quick::hello --json '{\"name\":\"world\"}'"
sleep
