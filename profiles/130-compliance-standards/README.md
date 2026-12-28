# 130 — Standards, regulations & policy compliance

Regulations are **policies + rules + proof**. The proof is not a document you write
once — it is evidence collected continuously from the observation layer
(logs/traces/metrics: 38, 41–43, 85, 129) and the immutable audit log (112).
This profile makes the loop concrete: policies are data, checks run against live
state, reports cite evidence per rule.

## Regulation → control → proof map

| Standard | What it requires | iii controls (profiles) | Proof / evidence source |
|---|---|---|---|
| **HIPAA** (Security Rule) | access control, audit controls, encryption, retention for PHI | RBAC 61–62, secrets 63, retention 70, audit-log 112, TLS/VPS 117 | audit log (112) + access logs (41) |
| **SOC 2** (CC criteria) | availability, confidentiality, processing integrity, change mgmt | monitoring 85/118/119, incident 23, deploys 116/122–124, access 61–63, audit 112 | metrics/traces (85, 129) + audit (112) |
| **PCI-DSS** | never store PAN, segmentation, access logging | Stripe tokenization 72, validation 64, tenancy 113, audit 112 | audit (112) + payment logs |
| **SOX** (financial) | immutable financial change trail, access reviews | audit-log 112, change pipeline 116/122, RBAC 62 | audit (112) + deploy history (122–124) |
| **GDPR / CCPA** | retention/deletion, export, consent, breach notice | retention 70, export API 03/34, audit 112, incident 23/118 | audit (112) + deletion records (70) |
| **ISO 27001 / FedRAMP** | ISMS: policies, risk, suppliers, continuous monitoring | policy-as-code (this profile), observation 38–43/85/129, incident 23 | compliance reports (this profile) |
| **Company policy** | anything your org decides (cost caps, guardrails, data residency) | cost 81, guardrails 80, rules enforced in CI (14/122), this profile | policy check reports |

## Try it

```sh
./switch 130
iii compose --up

# flip control flags (in production these are written by the services themselves)
curl -X POST localhost:8080/compliance/controls -d '{"flags":{"audit_log_present":true,"rbac_enabled":true,"encryption_enabled":true,"retention_set":true}}'

# check a built-in policy (hipaa-security, soc2-cc, pci-dss, gdpr) or your own
curl -X POST localhost:8080/compliance/check -d '{"name":"hipaa-security"}'

# define your own company policy as data
curl -X POST localhost:8080/compliance/policy -d '{"name":"cost-cap","standard":"company policy","rules":[{"id":"llm-spend","desc":"LLM spend under budget","evidence":"profile 81","check":"cost_capped"}]}'

# full report — every policy with per-rule evidence
curl localhost:8080/compliance/report
```

## Functions

| Function | Purpose |
|---|---|
| `compliance::define_policy` | store a policy (standard + rules + evidence refs) |
| `compliance::check` | evaluate a policy's rules, write a report |
| `compliance::report` | all policies + all check reports (the "proof") |
| `compliance::set_controls` | set control flags that checks evaluate |

## Why this is a layer, not a checkbox

Observability feeds compliance: every rule's evidence *is* observed data. When an
auditor asks "who accessed PHI last quarter?", the answer is a query against the
audit log — not a screenshot. When finance asks "did any change bypass review?",
the answer is the deploy history (122–124). Compliance here is just another
consumer of the platform's data.
