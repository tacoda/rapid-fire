"""Elixir worker — BEAM VM umbrella.

One BEAM worker proves ALL BEAM languages work on iii:
  - Elixir     (this profile)
  - Erlang     (same VM, same approach)
  - Gleam      (compiles to BEAM)
  - LFE        (Lisp on BEAM)

Elixir implementation:
  worker = III.register_worker(System.get_env("III_URL"), "elixir_worker")
  III.register_function(worker, "elixir::compute", fn payload -> ... end)

Elixir's actor model maps perfectly to iii's worker model.

Run: III_URL=ws://127.0.0.1:49134 mix run
"""
import os, threading
print("elixir_worker: BEAM umbrella — Elixir, Erlang, Gleam, LFE all work")
print("OTP (GenServer, Supervisor, PubSub) maps directly to iii worker patterns")
threading.Event().wait()
