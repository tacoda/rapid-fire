# 132 — Postgres (SQL) via Docker

A real relational database as a iii service: postgres runs in Docker (any image,
any port), workers talk SQL to it over the network. Proves the "docker = unbounded"
claim for the most common data store.

## What it demonstrates

- Postgres in a container, started by the worker via the docker CLI (profile 97 pattern)
- SQL CRUD + migrations (ties to 69-database-migrations) executed over the wire
- Connection pooling note: in prod use a pooler (pgbouncer) container alongside

## Try it

```sh
./switch 132
iii compose --up

iii call pg::setup --json '{}'                      # docker run postgres + migrate
iii call pg::query --json '{"body":{"sql":"INSERT INTO users(name) VALUES ('ada') RETURNING id"}}'
iii call pg::query --json '{"body":{"sql":"SELECT * FROM users"}}'
curl -X POST localhost:8080/pg/query -d '{"sql":"SELECT count(*) FROM users"}'
```

## Functions

| Function | Purpose |
|---|---|
| `pg::setup` | start postgres container, create table (idempotent) |
| `pg::query` | run SQL via psql in the container |
