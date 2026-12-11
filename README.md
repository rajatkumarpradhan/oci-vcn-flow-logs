# oci-vcn-flow-logs

**OCI VCN flow logs** in Terraform: one service log per subnet, a retention you choose, and a saved search over rejected flows, plus a dependency-free Python auditor that checks a capture policy before anyone turns it on.

Code and local tests only. Nothing here is deployed.

## Deployment status

**Not deployed. No log group, flow log or saved search in this repository exists in any tenancy.**

- The Terraform is formatted, initialized with `-backend=false`, validated, and exercised with `terraform test` against a **mocked provider** (`mock_provider "oci"`). Mocked applies prove wiring and assertions, not that a live tenancy accepts the flow log configuration.
- The Python tests run offline on hand-written JSON. `flowlog/sample_capture_config.json` is a **simulated** capture document, not an export from OCI Logging.
- CI runs the same offline checks. Green CI means the code formats, validates and passes its tests. It does not mean a flow log exists.
- Flow logs are billed by data volume, so cost depends entirely on traffic and on how tight the capture filter is. Nothing here has been priced against a real VCN.

## What it builds

```
terraform/
  modules/flowlog/        log group, one flow log per subnet, saved search for rejects
  environments/dev/       wires the module, tfvars example, terraform test
flowlog/
  capture_policy_auditor.py   capture policy checker (stdlib only)
  sample_capture_config.json  simulated sample input
tests/
  test_capture_policy_auditor.py
  test_hcl_hygiene.py
```

### Flow log configuration

| Setting | Value | Reason |
| --- | --- | --- |
| `log_type` | `SERVICE` | Flow logs are service logs, not custom logs |
| `source.service` / `category` | `flowlogs` / `flowlogs` | The VCN flow log source |
| `source.resource` | subnet OCID | One log per subnet, from `subnet_ids` |
| `retention_duration` | `retention_days * 86400` | Provider takes seconds; the variable takes days |
| captured fields | srcaddr, dstaddr, srcport, dstport, protocol, action | What an investigation actually reads |
| filter | `action = 'REJECT'` by default | Rejected flows are the signal; capturing everything is mostly noise and cost |

A saved search (`vcn-rejected-flows`) aggregates rejected flows by source address so the query is one click, not a rewrite under pressure.

## The auditor

```bash
python3 flowlog/capture_policy_auditor.py < flowlog/sample_capture_config.json
```

It flags:

- sampling rate outside 1-100, or not a number.
- retention under 30 days (too short to investigate) or over 365 (a storage bill).
- missing required fields, or an empty field list.
- an empty capture filter, which means every flow is written.
- no targets, a target without a resource, a duplicate target, or a role outside `prod`/`nonprod`/`shared-services`.
- an exemption with no reason or no `YYYY-MM-DD` expiry.

Output is `{"ok": ..., "verdict": "pass"|"fail", "findings": [...]}`.

## Tests

```bash
python3 -m unittest discover -s tests -v          # 29 tests
terraform fmt -check -recursive terraform
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/dev test    # 2 runs, 6 assertions
```

- `test_capture_policy_auditor.py` (19 tests): a clean document passes; every guardrail trips on a broken one; invalid JSON and non-object input are rejected.
- `test_hcl_hygiene.py` (10 tests): no real OCIDs or key material, no `terraform.tfvars`, module files present, log group plus flow log, `flowlogs` service and `SERVICE` log type, logs enabled, saved search focuses on rejects, environment wires the module, workflow exists.
- `tests/architecture.tftest.hcl`: one log per subnet, all enabled, service log type, retention in seconds for two different values, and the saved search mentions REJECT.

## Using it for real (not done here)

1. Pick the subnets. Start with the ones that carry traffic you would have to explain in an incident.
2. Decide retention from your investigation window, not from habit.
3. Watch the ingestion volume for a week before widening the filter; flow logs are billed on data.
4. Confirm the logs land in the group and that the saved search returns rows.

## License

MIT.
