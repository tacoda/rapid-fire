# 37 — Search index builder and query

Build a search index from documents, then query it. Uses fp for tokenization, state for the inverted index, and http for the search API.

## What this proves

fp::pipe for data transformation, state for index storage, http for query API. A complete search system from iii primitives.

## Workers

- `fp` (package://) — tokenization
- `state` (package://) — inverted index
- `http` (package://) — search API
- `search` (custom, path://) — indexing + query

## Setup

None. Just `./setup` once.

## Demo

```sh
./switch 37
iii compose --up

# Index some documents:
iii call search::index --json '{"id":"doc1","text":"iii is a process communication engine"}'
iii call search::index --json '{"id":"doc2","text":"workers register functions on the bus"}'
iii call search::index --json '{"id":"doc3","text":"the engine routes every call"}'

# Search:
curl 'http://127.0.0.1:3111/search?q=engine'
curl 'http://127.0.0.1:3111/search?q=workers'
```

## Switch

```sh
./switch 37
iii compose --up
```
