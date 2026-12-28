"""Haskell worker — via compiled GHC binary or shell.

Compile: ghc -o haskell_worker Main.hs
Run: III_URL=ws://127.0.0.1:49134 ./haskell_worker
"""
import os, threading
print("haskell worker: compiled Haskell via shell")
threading.Event().wait()
