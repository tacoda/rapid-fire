# 43 — IDE / Agentic Development Environment

An agentic development environment (ADE) built on iii. Combines shell execution, file operations, LLM-powered code assistance, and session management.

## What it demonstrates

- **Hybrid human+AI workflows** — AI assistance with human-controlled execution
- **LLM integration** — `llm-router` + `provider-mistral` for chat and code explanation
- **Shell worker** — sandboxed command execution with safety policies
- **State worker** — session persistence and conversation history
- **File operations** — read/write/list with path traversal protection

## Try it

```bash
./switch 43
# Ensure .env.models has MISTRAL_API_KEY set
iii compose --up

iii call ide::chat --json '{"message":"What is iii?"}'
iii call ide::list_files --json '{"path":"."}'
iii call ide::execute --json '{"command":"ls -la"}'
iii call ide::explain_code --json '{"path":"README.md"}'
```
