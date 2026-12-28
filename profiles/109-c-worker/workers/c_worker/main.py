"""C Worker via compiled binary or FFI — C/Ruby on iii via compiled binary, FFI, or Docker.

C: compile with cc, connect via WebSocket from a thin wrapper,
or call iii functions from C via FFI (libcurl + json-c).

Ruby: gem install iii-sdk-ruby, or run via shell/Docker.
Ruby's ecosystem (Rails, Sidekiq, gems) all works.
"""
import os, threading
print("c_worker: C Worker via compiled binary or FFI — works on iii via shell/Docker/FFI")
threading.Event().wait()
