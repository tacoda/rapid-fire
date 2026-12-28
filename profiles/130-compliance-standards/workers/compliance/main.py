"""Compliance standards — policy as code + proof.

Regulations (HIPAA, SOC 2, PCI-DSS, SOX, GDPR...) are policies + rules + PROOF.
The proof is not a document you write once — it is evidence continuously
collected from the observation layer (logs/traces/metrics: 38/41/85/129) and
the immutable audit log (112). This worker makes that loop concrete:
policies are data, checks run against live state, and reports cite evidence.
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="compliance"))

def _s(fn, p):
    return worker.call({"function_id": fn, "payload": p})

def _now():
    return datetime.now(timezone.utc).isoformat()

POLICIES_SCOPE = "compliance:policies"
REPORTS_SCOPE = "compliance:reports"

# Built-in starter policies. Each rule is evaluated against engine state scopes
# that the observation/audit layer writes (audit::log, metrics, logs...).
DEFAULT_POLICIES = {
    "hipaa-security": {
        "standard": "HIPAA Security Rule",
        "rules": [
            {"id": "access-control", "desc": "RBAC enforced on all PHI scopes", "evidence": "profiles 61-62", "check": "rbac_enabled"},
            {"id": "audit-controls", "desc": "immutable audit log of all PHI access", "evidence": "profile 112 (audit-log)", "check": "audit_log_present"},
            {"id": "encryption", "desc": "secrets + data encrypted, TLS in transit", "evidence": "profiles 63, 117", "check": "encryption_enabled"},
            {"id": "retention", "desc": "retention/deletion policy for PHI", "evidence": "profile 70", "check": "retention_set"},
        ],
    },
    "soc2-cc": {
        "standard": "SOC 2 Trust Services Criteria",
        "rules": [
            {"id": "availability", "desc": "monitoring + alerting + incident response", "evidence": "profiles 85, 118, 119, 23", "check": "monitoring_on"},
            {"id": "confidentiality", "desc": "access control + secrets management", "evidence": "profiles 61-63", "check": "access_control_on"},
            {"id": "change-mgmt", "desc": "all changes via deploy pipeline with rollback", "evidence": "profiles 116, 122-124", "check": "change_mgmt_on"},
            {"id": "audit-trail", "desc": "immutable log of changes and access", "evidence": "profile 112", "check": "audit_log_present"},
        ],
    },
    "pci-dss": {
        "standard": "PCI-DSS",
        "rules": [
            {"id": "no-pan-storage", "desc": "never store card PAN — tokenize via Stripe", "evidence": "profile 72 (stripe-payments), 64 (validation)", "check": "tokenization_on"},
            {"id": "network-segmentation", "desc": "cardholder env isolated (tenancy/network)", "evidence": "profiles 113, 44", "check": "segmentation_on"},
            {"id": "access-audit", "desc": "access to cardholder env logged + reviewed", "evidence": "profile 112", "check": "audit_log_present"},
        ],
    },
    "gdpr": {
        "standard": "GDPR / CCPA",
        "rules": [
            {"id": "retention-deletion", "desc": "data deleted on schedule + on request", "evidence": "profile 70 (data-retention)", "check": "retention_set"},
            {"id": "export", "desc": "data export for subject requests", "evidence": "profiles 34 (data-sync), 03 (web-api)", "check": "export_api_on"},
            {"id": "consent-audit", "desc": "consent + processing logged immutably", "evidence": "profile 112", "check": "audit_log_present"},
        ],
    },
}

def define_policy(payload):
    body = payload.get("body", {})
    name = body.get("name")
    if not name:
        return {"status_code": 400, "body": {"error": "name required"}}
    pol = {"name": name, "standard": body.get("standard", "company policy"),
           "rules": body.get("rules", []), "at": _now()}
    _s("state::set", {"scope": POLICIES_SCOPE, "key": name, "value": pol})
    return {"status_code": 201, "body": pol}

def _check_rule(rule):
    # In a real system each check queries the audit log / metrics / state written
    # by the observation layer. Here we check the control flags in state.
    flags = _s("state::get", {"scope": "compliance:controls", "key": "flags"}) or {}
    return bool(flags.get(rule.get("check"), False))

def check_policy(payload):
    body = payload.get("body", {})
    name = body.get("name", "")
    pol = _s("state::get", {"scope": POLICIES_SCOPE, "key": name})
    if pol is None and name in DEFAULT_POLICIES:
        pol = {"name": name, **DEFAULT_POLICIES[name]}
    if not pol:
        return {"status_code": 404, "body": {"error": "unknown policy", "known": list(DEFAULT_POLICIES)}}
    results = [{"rule": r["id"], "desc": r["desc"], "evidence": r["evidence"],
                "pass": _check_rule(r)} for r in pol.get("rules", [])]
    passed = sum(1 for r in results if r["pass"])
    rep = {"policy": name, "standard": pol.get("standard"), "passed": passed,
           "total": len(results), "results": results, "at": _now()}
    _s("state::set", {"scope": REPORTS_SCOPE, "key": f"{name}:{rep['at']}", "value": rep})
    return {"status_code": 200, "body": rep}

def report(payload):
    keys = _s("state::list_keys", {"scope": REPORTS_SCOPE})
    ks = keys.get("keys", []) if isinstance(keys, dict) else []
    reports = []
    for k in ks:
        v = _s("state::get", {"scope": REPORTS_SCOPE, "key": k})
        if v: reports.append(v)
    policies = dict(DEFAULT_POLICIES)
    keys2 = _s("state::list_keys", {"scope": POLICIES_SCOPE})
    for k in (keys2.get("keys", []) if isinstance(keys2, dict) else []):
        v = _s("state::get", {"scope": POLICIES_SCOPE, "key": k})
        if v: policies[k] = v
    return {"status_code": 200, "body": {"policies": list(policies), "reports": reports,
                                          "note": "proof = audit log (112) + observation data (38/41/85/129) referenced as evidence per rule"}}

def set_controls(payload):
    """Flip control flags (in real life these come from the services themselves)."""
    body = payload.get("body", {})
    flags = body.get("flags", {})
    _s("state::set", {"scope": "compliance:controls", "key": "flags", "value": flags})
    return {"status_code": 200, "body": {"flags": flags}}

worker.register_function("compliance::define_policy", define_policy)
worker.register_function("compliance::check", check_policy)
worker.register_function("compliance::report", report)
worker.register_function("compliance::set_controls", set_controls)
for m, p, f in [("POST", "/compliance/policy", "compliance::define_policy"),
                ("POST", "/compliance/check", "compliance::check"),
                ("GET", "/compliance/report", "compliance::report"),
                ("POST", "/compliance/controls", "compliance::set_controls")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p}}, f)
    o.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("compliance worker: define_policy / check / report / set_controls")
    threading.Event().wait()
