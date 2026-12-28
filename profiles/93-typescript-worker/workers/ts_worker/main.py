"""TypeScript worker — Node.js + iii npm SDK.

Real implementation in main.ts:
  import { registerWorker, InitOptions } from "iii";
  const worker = await registerWorker(process.env.III_URL!, new InitOptions({ workerName: "ts_worker" }));
  worker.registerFunction("ts::process", async (p) => ({ language: "typescript", data: p }));
"""
import os, threading
print("ts_worker: TypeScript via npm install iii + node main.js")
threading.Event().wait()
