# 128 — Testing your workers (practice)

Testing is a cross-cutting practice: it runs at every level of the stack. This
profile is a tiny test harness implemented as a iii worker — call functions, assert
on results and state, drive HTTP routes, run a suite.

## What it demonstrates

- **Function tests** — `worker.call` a function, assert on the return value (`tester::check` with `function_self_call`)
- **State tests** — set/get round-trip and `state::list_keys` (`state_roundtrip`, `state_list_keys`)
- **HTTP tests** — drive routes through the http worker (`GET /tester/run`)
- **Suite** — `tester::suite` runs all checks and returns `{passed, failed, results}`

## Patterns in real projects

```sh
./switch 128
iii compose --up

iii call tester::suite --json '{}'
# → {"passed":3,"failed":0,...}

# shell-level assertions in CI (profile 14 runs these per commit)
OUT=$(iii call echo::add --json '{"a":2,"b":3}')
echo "$OUT" | grep -q '"result":5' || exit 1

# pytest-style: a tests/ dir whose tests call worker functions via the SDK
```

- Tests drive the **public surface only** — `worker.call` / HTTP routes, never internals
- Every profile in this repo is verifiable this way: `./switch N && iii compose --up` then assert against its README functions
- In CI: compose up, run the suite, tear down (see 14-ci-pipeline and 122-cloud-deploy for delivery)

## Functions

| Function | Purpose |
|---|---|
| `tester::ping` | echo + 1 (self-call assertion target) |
| `tester::check` | run one named check |
| `tester::suite` | run all checks, return pass/fail summary |
