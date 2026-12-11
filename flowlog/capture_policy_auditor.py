"""VCN flow log capture policy auditor (dependency-free).

Checks a flow log capture document before it is turned on: sampling rate in a
sane range, retention long enough to investigate, the fields an investigation
actually needs, a capture filter that is not empty, and exemptions that carry a
reason and an expiry. Offline checks only; it does not call OCI Logging.

Input shape:

  {"capture": {"sampling_rate": 100, "retention_days": 90,
               "fields": ["srcaddr", "dstaddr", "srcport", "dstport", "protocol", "action"],
               "filter": "action = 'REJECT'"},
   "targets": [{"resource": "subnet-a", "role": "prod"}],
   "exemptions": [{"resource": "subnet-legacy", "reason": "no flow log support", "expires": "2027-03-31"}]}

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import json
import sys

REQUIRED_FIELDS = ("srcaddr", "dstaddr", "srcport", "dstport", "protocol", "action")
MIN_RETENTION_DAYS = 30
MAX_RETENTION_DAYS = 365
VALID_ROLES = ("prod", "nonprod", "shared-services")
DATE_RE = __import__("re").compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_capture(capture):
    """Return problems with the capture block."""
    if not isinstance(capture, dict):
        return ["capture must be a JSON object"]
    problems = []
    rate = capture.get("sampling_rate")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        problems.append("sampling_rate must be a number")
    elif not 1 <= rate <= 100:
        problems.append("sampling_rate must be between 1 and 100")
    retention = capture.get("retention_days")
    if isinstance(retention, bool) or not isinstance(retention, int):
        problems.append("retention_days must be a whole number")
    elif retention < MIN_RETENTION_DAYS:
        problems.append("retention_days must be at least %d to investigate an incident" % MIN_RETENTION_DAYS)
    elif retention > MAX_RETENTION_DAYS:
        problems.append("retention_days above %d is usually a storage bill, not a control" % MAX_RETENTION_DAYS)
    fields = capture.get("fields")
    if not isinstance(fields, list) or not fields:
        problems.append("fields must be a non-empty list")
    else:
        missing = [f for f in REQUIRED_FIELDS if f not in fields]
        if missing:
            problems.append("fields missing required entries: %s" % ", ".join(missing))
    capture_filter = capture.get("filter")
    if not isinstance(capture_filter, str) or not capture_filter.strip():
        problems.append("filter must not be empty: capturing every flow is expensive and noisy")
    return problems


def validate_targets(targets):
    """Return problems with the target list."""
    if not isinstance(targets, list) or not targets:
        return ["targets must be a non-empty JSON array"]
    problems = []
    seen = set()
    for target in targets:
        if not isinstance(target, dict):
            problems.append("every target must be a JSON object")
            continue
        resource = target.get("resource")
        if not isinstance(resource, str) or not resource.strip():
            problems.append("target is missing a resource name")
            continue
        if resource in seen:
            problems.append("duplicate target %r" % resource)
        seen.add(resource)
        if target.get("role") not in VALID_ROLES:
            problems.append("target %r has role %r, expected one of %s"
                            % (resource, target.get("role"), VALID_ROLES))
    return problems


def validate_exemptions(exemptions):
    """Return problems with the exemption list."""
    if exemptions is None:
        return []
    if not isinstance(exemptions, list):
        return ["exemptions must be a JSON array when present"]
    problems = []
    for item in exemptions:
        if not isinstance(item, dict):
            problems.append("every exemption must be a JSON object")
            continue
        label = item.get("resource", "<unnamed>")
        if not item.get("reason"):
            problems.append("exemption %r has no reason" % label)
        expires = item.get("expires")
        if not isinstance(expires, str) or not DATE_RE.match(expires):
            problems.append("exemption %r needs an expiry date (YYYY-MM-DD)" % label)
    return problems


def audit_document(doc):
    """Audit a parsed capture document and return a list of findings."""
    findings = []
    findings.extend(validate_capture(doc.get("capture", {})))
    findings.extend(validate_targets(doc.get("targets", [])))
    findings.extend(validate_exemptions(doc.get("exemptions")))
    return findings


def handle(raw):
    """Entry point: raw JSON document -> result dict."""
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    findings = audit_document(doc)
    return {"ok": True, "verdict": "pass" if not findings else "fail", "findings": findings}


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
