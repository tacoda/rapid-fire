# iii-sdk-ruby — an idiomatic Ruby SDK for the iii engine.
#
# Reads like English. Writes like Ruby.
#
#   worker = III.connect "ws://127.0.0.1:49134", as: "greeter"
#   worker.serve "greeter::hello" do |payload|
#     { message: "Hello, #{payload[:name]}!" }
#   end
#   worker.listen_to "queue::on-message", topic: "events", then_call: "greeter::handle"
#   count = worker.ask "state::get", scope: "demo", key: "counter"
#
# Under the hood it speaks the same six-message wire protocol over WebSocket.

require "socket"
require "json"
require "securerandom"

module III
  VERSION = "0.1.0"

  class Error < StandardError; end

  class InvocationError < Error
    attr_reader :code
    def initialize(code, message)
      @code = code
      super("#{code}: #{message}")
    end
  end

  class Worker
    attr_reader :name

    def initialize(url, name:)
      @url = url
      @name = name
      @handlers = {}       # function_id => proc
      @listeners = {}      # observer id => ObserverHandle
      @pending = {}        # call_id => Queue
      @seq = 0
    end

    # Connect to the engine and start listening. Blocks the calling thread
    # only until connected; the message loop runs in a background thread.
    def connect!
      uri = parse(@url)
      @socket = TCPSocket.new(uri[:host], uri[:port])
      say type: "hello", worker_name: @name
      @thread = Thread.new { listen }
      self
    end

    # ── Serve: register a function ──────────────────────────────────────
    #   worker.serve "greeter::hello" do |payload|
    #     { message: "Hello, #{payload["name"]}!" }
    #   end
    def serve(function_id, &block)
      @handlers[function_id] = block
      say type: "register", function_id: function_id,
          request_schema: { type: "object" }, response_schema: { type: "object" }
      block
    end
    alias handle serve
    alias define serve

    # ── Listen: observe an event source ──────────────────────────────────
    #   worker.listen_to "queue::on-message", topic: "events",
    #                    then_call: "greeter::handle"
    #   worker.listen_to "http::on-request", method: "GET", path: "/ping",
    #                    then_call: "greeter::ping"
    def listen_to(source, args = {}, then_call:, id: nil)
      id ||= SecureRandom.hex(4)
      handle = ObserverHandle.new(id, source, args, then_call)
      @listeners[id] = handle
      say type: "observe", id: id,
          source: { function_id: source, args: args },
          target: { function_id: then_call }
      handle
    end
    alias watch listen_to
    alias when_event listen_to

    # Wait until a listener is confirmed by the engine.
    #   worker.listen_to(...).once_ready
    def once_ready(timeout = 30)
      deadline = Time.now + timeout
      sleep 0.05 until @ready || Time.now > deadline
      raise Error, "listener not ready after #{timeout}s" unless @ready
      self
    end

    # ── Ask: call a function and wait for the answer ─────────────────────
    #   result = worker.ask "state::get", scope: "demo", key: "count"
    def ask(function_id, payload = {}, timeout: 30)
      call_id = next_id
      q = Queue.new
      @pending[call_id] = q
      say type: "call", id: call_id, function_id: function_id,
          payload: symbolize(payload), timeout_ms: timeout * 1000
      reply = q.pop
      raise InvocationError.new(reply["code"], reply["message"]) if reply["error"]
      reply["payload"]
    end
    alias invoke ask
    alias call ask

    # ── Tell: fire-and-forget (no answer expected) ───────────────────────
    #   worker.tell "logger::log", level: "info", message: "hi"
    def tell(function_id, payload = {})
      say type: "call", id: next_id, function_id: function_id,
          payload: symbolize(payload), action: "void"
      nil
    end
    alias notify tell
    alias emit tell

    # ── Publish: put a message on a durable topic ───────────────────────
    #   worker.publish "events", kind: "user_signup", user_id: 42
    def publish(topic, data = {})
      tell "iii::durable::publish", topic: topic, data: data
    end

    private

    def listen
      loop do
        line = @socket&.gets
        break unless line
        handle(JSON.parse(line))
      end
    rescue => e
      warn "iii [#{@name}]: #{e.message}"
    end

    def handle(msg)
      case msg["type"]
      when "welcome" then @connected = true
      when "observed"
        @listeners[msg["id"]]&.mark_ready
      when "invoke"
        handler = @handlers[msg["function_id"]]
        if handler
          result = handler.call(symbolize(msg["payload"] || {}))
          say type: "result", call_id: msg["call_id"], payload: result
        else
          say type: "result", call_id: msg["call_id"],
              error: { code: "NOT_FOUND", message: "no handler for #{msg['function_id']}" }
        end
      when "observation"
        handler = @handlers[msg.dig("target", "function_id")]
        handler&.call(symbolize(msg["payload"] || {}))
      when "result"
        @pending.delete(msg["call_id"])&.push(msg)
      when "error"
        @pending.delete(msg["call_id"])&.push(
          { "error" => true, "code" => msg["code"], "message" => msg["message"] })
      end
    end

    def say(obj)
      @socket&.puts(JSON.generate(obj))
    end

    def next_id
      @seq += 1
      "#{@name}-#{@seq}"
    end

    def symbolize(obj)
      case obj
      when Hash then obj.transform_keys(&:to_s)
      else obj
      end
    end

    def parse(url)
      url =~ %r{ws://([^:/]+):(\d+)} or raise Error, "bad url: #{url}"
      { host: Regexp.last_match(1), port: Regexp.last_match(2).to_i }
    end
  end

  class ObserverHandle
    attr_reader :id, :source, :args, :target
    def initialize(id, source, args, target)
      @id, @source, @args, @target = id, source, args, target
    end
    def mark_ready; @ready = true; end
    def ready?; @ready; end
    def once_ready(timeout = 30)
      deadline = Time.now + timeout
      sleep 0.05 until @ready || Time.now > deadline
      raise Error, "not ready" unless @ready
      self
    end
  end

  # III.connect "ws://127.0.0.1:49134", as: "greeter"
  def self.connect(url, as:)
    Worker.new(url, name: as).connect!
  end
end
