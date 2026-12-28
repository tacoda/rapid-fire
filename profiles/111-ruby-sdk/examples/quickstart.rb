#!/usr/bin/env ruby
# frozen_string_literal: true

# Ten lines. That's the whole worker.

require "iii"  # gem install iii-sdk-ruby

worker = III.connect ENV["III_URL"], as: "quickie"

worker.serve "quickie::hi" do |payload|
  { hi: payload["name"] || "there" }
end

puts "saying hi — call: iii call quickie::hi --json '{\"name\":\"iii\"}'"
sleep
