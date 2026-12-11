import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = os.path.join(ROOT, "terraform", "modules", "flowlog")
ENV = os.path.join(ROOT, "terraform", "environments", "dev")

OCID_RE = re.compile(r"ocid1\.[a-z0-9]+\.oc1\.[a-z0-9-]+\.[a-z0-9]{20,}", re.I)
KEY_RE = re.compile(r"BEGIN (RSA |EC )?PRIVATE KEY-----\n[A-Za-z0-9+/=]{40,}")


def tf_files():
    for base in (MODULE, ENV):
        for dirpath, _dirs, files in os.walk(base):
            for name in files:
                if name.endswith(".tf"):
                    yield os.path.join(dirpath, name)


class TestNoSecrets(unittest.TestCase):
    def test_no_real_ocids(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertEqual(OCID_RE.findall(fh.read()), [], path)

    def test_no_key_material(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertIsNone(KEY_RE.search(fh.read()), path)

    def test_tfvars_not_committed(self):
        self.assertFalse(os.path.exists(os.path.join(ENV, "terraform.tfvars")))


class TestStructure(unittest.TestCase):
    def test_module_files(self):
        for name in ("versions.tf", "variables.tf", "main.tf", "outputs.tf"):
            self.assertTrue(os.path.exists(os.path.join(MODULE, name)), name)

    def test_log_group_and_flow_log(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("oci_logging_log_group", body)
        self.assertIn("oci_logging_log", body)

    def test_flow_log_uses_flowlogs_service(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertRegex(body, r'service\s*=\s*"flowlogs"')
        self.assertRegex(body, r'log_type\s*=\s*"SERVICE"')

    def test_flow_log_is_enabled(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("is_enabled", body)

    def test_saved_search_for_rejects(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("oci_logging_log_saved_search", body)
        self.assertIn("REJECT", body)

    def test_environment_wires_module(self):
        with open(os.path.join(ENV, "main.tf")) as fh:
            self.assertIn('source = "../../modules/flowlog"', fh.read())

    def test_workflow_exists(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, ".github", "workflows", "ci.yml")))


if __name__ == "__main__":
    unittest.main()
