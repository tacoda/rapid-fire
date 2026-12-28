# iii-sdk-ruby.gemspec — publish your SDK as a Ruby gem.
#
# Build:  gem build iii-sdk-ruby.gemspec
# Publish: gem push iii-sdk-ruby-0.1.0.gem   (requires rubygems.org account)

require_relative "lib/iii/version" rescue nil

Gem::Specification.new do |spec|
  spec.name          = "iii-sdk-ruby"
  spec.version       = "0.1.0"
  spec.authors       = ["Your Name"]
  spec.summary       = "Ruby SDK for the iii process communication engine"
  spec.description   = "Connect workers to an iii engine over WebSocket. " \
                       "Register functions, observe sources, call functions. " \
                       "Built from scratch in pure Ruby — no native extensions."
  spec.homepage      = "https://github.com/yourname/iii-sdk-ruby"
  spec.license       = "MIT"
  spec.required_ruby_version = ">= 3.0"

  spec.files = Dir["lib/**/*", "README.md"]
  spec.require_paths = ["lib"]

  # Zero runtime dependencies — pure Ruby stdlib (socket, json)
  # This is the point: the protocol is simple enough to implement anywhere.
end
