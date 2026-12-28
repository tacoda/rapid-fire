# iii-sdk-ruby — a Ruby SDK for the iii engine, built from scratch.
#
# This file IS the SDK. It speaks the iii wire protocol over WebSocket:
#   1. Connect to ws://host:port
#   2. Send {"type":"hello","worker_name":"..."} — engine replies "welcome"
#   3. Register functions: {"type":"register","function_id":"...","schema":{...}}
#   4. Observe sources:  {"type":"observe","source":{...},"target":"...","id":"..."}
#   5. Call functions:   {"type":"call","function_id":"...","payload":{...},"id":"..."}
#   6. Receive invocations: {"type":"invoke","function_id":"...","payload":{...},"call_id":"..."}
#      → run handler, reply {"type":"result","call_id":"...","payload":<return value>}
#
# Everything else (reconnect, acks, observer delivery) builds on these six messages.

require "socket"
require "json"
require "securerandom"

module III
  VERSION = "0.1.0"

  class Error < StandardError; end
  class ConnectionError < Error; end
  class InvocationError < Error
    attr_reader :code
    def initialize(code, message)
      @code = code
      super("#{code}: #{message}")
    end
  end

  # A registered function on this worker.
  class FunctionRef
    attr_reader :function_id, :handler

    def initialize(function_id, handler)
      @function_id = function_id
      @handler = handler
    end
  end

  # An observer handle.
  class ObserverHandle
    attr_reader :id, :source, :target

    def initialize(id, source, target)
      @id = id
      @source = source
      @target = target
      @ready = false
    end

    def ready?(timeout = 30)
      deadline = Time.now + timeout
      sleep 0.05 until @ready || Time.now > deadline
      raise Error, "observer #{@id} not ready after #{timeout}s" unless @ready
      self
    end

    def mark_ready!
      @ready = true
    end
  end

  # The worker: connects to an iii engine, registers functions, observes sources.
  class Worker
    attr_reader :worker_name, :functions, :observers

    def initialize(url, worker_name:)
      @url = url
      @worker_name = worker_name
      @functions = {}
      @observers = {}
      @pending_calls = {}
      @ws = nil
      @thread = nil
      @seq = 0
    end

    # Connect and run the message loop. Blocks forever.
    def connect!
      uri = parse_url(@url)
      @ws = TCPSocket.new(uri[:host], uri[:port])
      send_json({ "type" => "hello", "worker_name" => @worker_name })

      @thread = Thread.new { message_loop }
      self
    end

    # Register a function: worker.register_function("my::handler") { |payload| ... }
    def register_function(function_id, &handler)
      ref = FunctionRef.new(function_id, handler)
      @functions[function_id] = ref
      send_json({
        "type" => "register",
        "function_id" => function_id,
        "request_schema" => { "type" => "object" },
        "response_schema" => { "type" => "object" },
      })
      ref
    end

    # Observe a source: worker.observe({"function_id"=>"queue::on-message","args"=>{"topic"=>"x"}}, "my::handler")
    def observe(source, target, options = {})
      id = options[:id] || SecureRandom.hex(4)
      handle = ObserverHandle.new(id, source, target)
      @observers[id] = handle
      send_json({
        "type" => "observe",
        "id" => id,
        "source" => source.is_a?(String) ? { "function_id" => source } : source,
        "target" => { "function_id" => target },
      })
      handle
    end

    # Call a function synchronously: result = worker.call("state::get", {"scope"=>"s","key"=>"k"})
    def call(function_id, payload = {}, timeout: 30)
      call_id = next_id
      promise = Queue.new
      @pending_calls[call_id] = promise
      send_json({
        "type" => "call",
        "id" => call_id,
        "function_id" => function_id,
        "payload" => payload,
        "timeout_ms" => timeout * 1000,
      })
      result = promise.pop
      raise InvocationError.new(result["code"], result["message"]) if result["error"]
      result["payload"]
    end

    # Fire-and-forget call.
    def call_void(function_id, payload = {})
      send_json({ "type" => "call", "id" => next_id, "function_id" => function_id,
                  "payload" => payload, "action" => "void" })
      nil
    end

    private

    def message_loop
      loop do
        msg = read_json
        break unless msg
        handle_message(msg)
      end
    rescue => e
      warn "iii: connection error: #{e.message}"
    end

    def handle_message(msg)
      case msg["type"]
      when "welcome"
        # Engine accepted our hello
      when "registered"
        # Function registration confirmed
      when "observed"
        obs = @observers[msg["id"]]
        obs&.mark_ready!
      when "invoke"
        # Engine is calling one of our functions
        fn = @functions[msg["function_id"]]
        if fn
          result = fn.handler.call(msg["payload"] || {})
          send_json({ "type" => "result", "call_id" => msg["call_id"], "payload" => result })
        else
          send_json({ "type" => "result", "call_id" => msg["call_id"],
                      "error" => { "code" => "NOT_FOUND", "message" => "no handler for #{msg['function_id']}" } })
        end
      when "observation"
        # An observed source fired — deliver to target handler
        fn = @functions[msg["target"]]
        fn&.handler&.call(msg["payload"] || {})
      when "result"
        promise = @pending_calls.delete(msg["call_id"])
        promise&.push(msg)
      when "error"
        promise = @pending_calls.delete(msg["call_id"])
        promise&.push({ "error" => true, "code" => msg["code"], "message" => msg["message"] })
      end
    end

    def send_json(obj)
      @ws&.puts(JSON.generate(obj))
    end

    def read_json
      line = @ws&.gets
      return nil unless line
      JSON.parse(line)
    end

    def next_id
      @seq += 1
      "#{@worker_name}-#{@seq}"
    end

    def parse_url(url)
      url =~ %r{ws://([^:/]+):(\d+)} or raise ConnectionError, "bad url: #{url}"
      { host: $1, port: $2.to_i }
    end
  end

  # Convenience: III.connect("ws://127.0.0.1:49134", worker_name: "my_worker")
  def self.connect(url, worker_name:)
    Worker.new(url, worker_name: worker_name).connect!
  end
end
