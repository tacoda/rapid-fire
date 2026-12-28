# 14-ci-pipeline — build → test → deploy via queue + shell

A CI system built from `queue` + `shell` + a custom `pipeline` worker.
Commits trigger builds, builds run tests, tests gate deploys. No agentic
components — pure deterministic automation.
