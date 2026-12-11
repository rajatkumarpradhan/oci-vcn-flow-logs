import json
import unittest

from flowlog import capture_policy_auditor as auditor

GOOD = {
    "capture": {"sampling_rate": 100, "retention_days": 90,
                "fields": ["srcaddr", "dstaddr", "srcport", "dstport", "protocol", "action"],
                "filter": "action = 'REJECT'"},
    "targets": [{"resource": "prod-web-subnet", "role": "prod"}],
    "exemptions": [{"resource": "legacy", "reason": "migration", "expires": "2027-03-31"}],
}


def good():
    return json.loads(json.dumps(GOOD))


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(auditor.handle("{")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(auditor.handle("[]")["error"], "document must be a JSON object")

    def test_good_passes(self):
        out = auditor.handle(json.dumps(GOOD))
        self.assertTrue(out["ok"])
        self.assertEqual(out["verdict"], "pass")
        self.assertEqual(out["findings"], [])


class TestCapture(unittest.TestCase):
    def test_sampling_out_of_range(self):
        for rate in (0, 101):
            doc = good()
            doc["capture"]["sampling_rate"] = rate
            self.assertTrue(any("sampling_rate" in f for f in auditor.audit_document(doc)), rate)

    def test_sampling_not_a_number(self):
        doc = good()
        doc["capture"]["sampling_rate"] = "high"
        self.assertTrue(any("sampling_rate" in f for f in auditor.audit_document(doc)))

    def test_short_retention(self):
        doc = good()
        doc["capture"]["retention_days"] = 7
        self.assertTrue(any("retention_days" in f for f in auditor.audit_document(doc)))

    def test_excessive_retention(self):
        doc = good()
        doc["capture"]["retention_days"] = 400
        self.assertTrue(any("retention_days" in f for f in auditor.audit_document(doc)))

    def test_retention_not_whole(self):
        doc = good()
        doc["capture"]["retention_days"] = 90.5
        self.assertTrue(any("whole number" in f for f in auditor.audit_document(doc)))

    def test_missing_required_fields(self):
        doc = good()
        doc["capture"]["fields"] = ["srcaddr", "dstaddr"]
        self.assertTrue(any("missing required entries" in f for f in auditor.audit_document(doc)))

    def test_empty_fields(self):
        doc = good()
        doc["capture"]["fields"] = []
        self.assertTrue(any("fields must be a non-empty list" in f for f in auditor.audit_document(doc)))

    def test_empty_filter(self):
        doc = good()
        doc["capture"]["filter"] = "  "
        self.assertTrue(any("filter must not be empty" in f for f in auditor.audit_document(doc)))


class TestTargets(unittest.TestCase):
    def test_no_targets(self):
        doc = good()
        doc["targets"] = []
        self.assertIn("targets must be a non-empty JSON array", auditor.audit_document(doc))

    def test_target_without_resource(self):
        doc = good()
        doc["targets"] = [{"role": "prod"}]
        self.assertTrue(any("missing a resource" in f for f in auditor.audit_document(doc)))

    def test_bad_role(self):
        doc = good()
        doc["targets"] = [{"resource": "a", "role": "production"}]
        self.assertTrue(any("expected one of" in f for f in auditor.audit_document(doc)))

    def test_duplicate_target(self):
        doc = good()
        doc["targets"] = [{"resource": "a", "role": "prod"}, {"resource": "a", "role": "prod"}]
        self.assertTrue(any("duplicate target" in f for f in auditor.audit_document(doc)))


class TestExemptions(unittest.TestCase):
    def test_missing_reason(self):
        doc = good()
        del doc["exemptions"][0]["reason"]
        self.assertTrue(any("no reason" in f for f in auditor.audit_document(doc)))

    def test_bad_expiry(self):
        doc = good()
        doc["exemptions"][0]["expires"] = "soon"
        self.assertTrue(any("expiry date" in f for f in auditor.audit_document(doc)))

    def test_absent_is_fine(self):
        doc = good()
        del doc["exemptions"]
        self.assertEqual(auditor.audit_document(doc), [])

    def test_not_a_list(self):
        doc = good()
        doc["exemptions"] = "none"
        self.assertTrue(any("exemptions must be a JSON array" in f for f in auditor.audit_document(doc)))


if __name__ == "__main__":
    unittest.main()
