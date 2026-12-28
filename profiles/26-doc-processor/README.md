# 26 — AI document understanding

Upload PDF/Word/Excel → agent extracts structured data → stores in state. Document understanding as a service.

## What this proves

Document AI pipeline: upload → queue → agent reads the file (document/pdf workers) → extracts structured fields → stores in state. Document understanding as a service.

## Workers

- `http` — document submission
- `queue` — processing tasks
- `document` + `pdf` — file reading
- `harness` + `provider-mistral` — extraction agent
- `state` — extracted data
- `processor` (custom, path://) — pipeline orchestrator

## Setup

```sh
cp .env.models.template .env.models
# Edit .env.models — set MISTRAL_API_KEY
```

## Demo

```sh
./switch 26
iii compose --up

# Submit a document for processing:
curl -X POST http://127.0.0.1:3111/documents \
  -H 'Content-Type: application/json' \
  -d '{"path":"/path/to/invoice.pdf","extract":["invoice_number","total","date"]}'

# Check processing status:
iii call processor::status --json '{}'
```

## Switch

```sh
./switch 26
iii compose --up
```
