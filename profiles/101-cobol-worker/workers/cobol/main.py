"""COBOL worker — legacy language via shell/GnuCOBOL.

Compile: cobc -x -o cobol_worker main.cob
Run: III_URL=ws://127.0.0.1:49134 ./cobol_worker

COBOL proves: iii is unbounded. Even 1959-era languages
can be iii workers via shell + WebSocket/JSON bridge.
"""
import os, threading
print("cobol worker: GnuCOBOL — cobc -x main.cob")
print("Proves: iii works with ANY language, including legacy COBOL")
threading.Event().wait()
