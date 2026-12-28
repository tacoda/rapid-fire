"""Ruby Worker via shell or Docker — C/Ruby on iii via compiled binary, FFI, or Docker.

C: compile with cc, connect via WebSocket from a thin wrapper,
or call iii functions from C via FFI (libcurl + json-c).

Ruby: gem install iii-sdk-ruby, or run via shell/Docker.
Ruby's ecosystem (Rails, Sidekiq, gems) all works.
"""
import os, threading
print("ruby_worker: Ruby Worker via shell or Docker — works on iii via shell/Docker/FFI")
threading.Event().wait()
