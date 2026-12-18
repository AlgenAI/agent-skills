"""Law profiles of the shared scanner: what changes between the DPDP and GDPR scans, and that
worker processes scan with the same profile as the parent. Every fixture is synthetic.
Standard library only: python3 -m unittest."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "shared")
sys.path.insert(0, SHARED)

from privacy_scan import profile, scan, to_md  # noqa: E402

SCRIPTS = {name: os.path.join(HERE, "..", "skills", f"{name}-review", "scripts", "scan.py")
           for name in ("dpdp", "gdpr")}

REDACTOR = """import re
EMAIL = re.compile(r"[\\w.+-]+@[\\w-]+\\.[\\w.]+")
PHONE = re.compile(r"\\+\\d{6,14}")
def redact(text):
    text = EMAIL.sub("[email]", text)
    return PHONE.sub("[phone]", text)
# mask scrub sanitize redact pii
"""
TERRAFORM = """resource "aws_cloudwatch_log_group" "api" {
  name              = "/svc/api"
  retention_in_days = 400
}
resource "aws_cloudwatch_log_group" "worker" {
  name              = "/svc/worker"
  retention_in_days = 30
}
"""


def write(root: str, rel: str, text: str) -> None:
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Profiles(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="profile-")
        write(self.root, "app/redact.py", REDACTOR)
        write(self.root, "infra/logs.tf", TERRAFORM)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        profile.use("dpdp")

    def test_unknown_profile_is_refused(self):
        with self.assertRaises(ValueError):
            profile.use("ccpa")

    def test_redaction_coverage_follows_the_law(self):
        dpdp = scan(self.root, 20, use_git=False, profile_name="dpdp")
        self.assertIn("Aadhaar", dpdp["redaction_coverage"][0])
        gdpr = scan(self.root, 20, use_git=False, profile_name="gdpr")
        lead = gdpr["redaction_coverage"][0]
        self.assertIn("IBAN", lead)
        self.assertIn("national ID", lead)
        self.assertNotIn("email address", lead)  # the redactor has an email pattern
        self.assertNotIn("Aadhaar", lead)

    def test_log_retention_lead_follows_the_law(self):
        dpdp = "\n".join(scan(self.root, 20, use_git=False, profile_name="dpdp")["iac_risks"])
        self.assertIn("30 days, under one year (C4)", dpdp)
        self.assertNotIn("400 days", dpdp)
        gdpr = "\n".join(scan(self.root, 20, use_git=False, profile_name="gdpr")["iac_risks"])
        self.assertIn("400 days (C4, E1", gdpr)
        self.assertIn("30 days (C4, E1", gdpr)
        self.assertNotIn("under one year", gdpr)

    def test_report_title_and_redaction_heading(self):
        md = to_md(scan(self.root, 20, use_git=False, profile_name="gdpr"))
        self.assertTrue(md.startswith("# GDPR scan"))
        self.assertIn("without common EU identifiers", md)
        self.assertNotIn("Indian", md)

    def test_each_skill_script_selects_its_profile(self):
        for name, script in SCRIPTS.items():
            out = subprocess.run([sys.executable, "-I", script, self.root, "--no-git"],
                                 capture_output=True, text=True, check=True).stdout
            self.assertTrue(out.startswith(f"# {name.upper()} scan"), out[:40])

    def test_worker_processes_use_the_parent_profile(self):
        # Enough files to start workers (PARALLEL_MIN_FILES); spawned workers do not inherit
        # module state on macOS and Windows, so the profile must travel with the initialiser.
        for i in range(210):
            write(self.root, f"pad/f{i}.py", "x = 1\n")
        out = subprocess.run([sys.executable, "-I", SCRIPTS["gdpr"], self.root, "--no-git",
                              "--jobs", "2"], capture_output=True, text=True, check=True).stdout
        self.assertIn("app/redact.py: redaction or masking patterns; no sign of IBAN", out)
        self.assertNotIn("Aadhaar", out)


if __name__ == "__main__":
    unittest.main()
