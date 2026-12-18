"""Tests for skills/dpdp-review/scripts/scan.py. Standard library only: python3 -m unittest.

Every fixture is synthetic. Each case pins a lead the scanner must find, or noise it must not
report, so a change to a pattern shows up here first.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "dpdp-review", "scripts", "scan.py")
sys.path.insert(0, os.path.dirname(SCRIPT))

import scan  # noqa: E402

HAS_GIT = shutil.which("git") is not None


def write(root: str, rel: str, text: str) -> None:
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def git_init(root: str) -> None:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    for cmd in (["init", "-q"], ["add", "-A", "-f"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-c", f"core.hooksPath={os.devnull}", "-C", root, *cmd],
                       check=True, env=env, capture_output=True)


class RepoCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="dpdp-scan-")

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def run_scan(self, **kw) -> dict:
        return scan.scan(self.root, 50, kw.get("extra"), use_git=kw.get("use_git", False),
                         git_history=kw.get("git_history", False), jobs=kw.get("jobs", 1))


class PersonalDataKinds(RepoCase):
    def kinds(self, line: str) -> set:
        write(self.root, "app/x.py", line + "\n")
        return set(self.run_scan()["pii_by_kind"])

    def test_common_code_words_are_not_personal_data(self):
        noise = [
            "uid = upload['id']",
            "def type_signature(fn): pass",
            "schema_fingerprint = hash(x)",
            "@app.get('/health')",
            "run_diagnostics()",
            "minor_version = 3",
            "amplitude = wave.amplitude",
        ]
        for line in noise:
            with self.subTest(line=line):
                found = self.kinds(line) & {"aadhaar", "biometric_photo", "health", "child"}
                self.assertEqual(found, set())

    def test_sensitive_kinds_are_found(self):
        cases = {
            "aadhaar_number = ''": "aadhaar",
            "sick_leave_days = 0": "health",
            "employee_id = 1": "employee_hr",
            "first_name = ''": "person_name",
            "customer_id = 1": "customer_ids",
            "profile_photo = ''": "biometric_photo",
            "is_minor = False": "child",
        }
        for line, kind in cases.items():
            with self.subTest(line=line):
                self.assertIn(kind, self.kinds(line))

    def test_extra_patterns_add_kinds(self):
        write(self.root, "app/x.py", "booking_ref = 'x'\n")
        result = self.run_scan(extra={"pii": {"booking_ref": r"booking_?ref"}})
        self.assertIn("booking_ref", result["pii_by_kind"])


class ConfigAndStatements(RepoCase):
    def test_privacy_switches(self):
        write(self.root, "deploy/env.template",
              "APP_TRACE_CONVERSATION_CONTENT=true\nAPP_TRACE_CONVERSATION_CONTENT_X=false\n")
        write(self.root, "app/auth.py",
              'opts = {"verify_aud": False}\n'
              'tenant_id = os.environ.get("TENANT_ID", "common")\n')
        write(self.root, "config/app.yaml", "conversation_retention_days: 0\n")
        write(self.root, "web/a.ts", "return ok ? expiry : null;\n")
        risks = "\n".join(self.run_scan()["config_risks"])
        self.assertIn("deploy/env.template:1 content capture", risks)
        self.assertNotIn("deploy/env.template:2", risks)
        self.assertIn("app/auth.py:1 token validation turned off", risks)
        self.assertIn("app/auth.py:2 identity provider accepts any tenant", risks)
        self.assertIn("config/app.yaml:1 retention", risks)
        self.assertNotIn("web/a.ts", risks)

    def test_identity_provider_tenant_needs_a_real_setting(self):
        write(self.root, "app/models.py",
              'tenant = relationship("Tenant", back_populates="organizations")\n'
              'op.create_index("ix", "organizations", ["tenant_id"])\n'
              'AUTHORITY = "https://login.microsoftonline.com/common/v2.0"\n'
              'TENANT = "organizations"\n')
        risks = "\n".join(self.run_scan()["config_risks"])
        self.assertNotIn("app/models.py:1 ", risks)
        self.assertNotIn("app/models.py:2 ", risks)
        self.assertIn("app/models.py:3 identity provider accepts any tenant", risks)
        self.assertIn("app/models.py:4 identity provider accepts any tenant", risks)

    def test_consent_defaults_and_tokens_in_urls(self):
        write(self.root, "app/user.py",
              "marketing_emails_enabled = Column(Boolean, default=True)\n"
              "newsletter_opt_in = Column(Boolean, server_default=sa.text('true'))\n"
              "security_alerts_enabled = Column(Boolean, default=True)\n"
              "marketing_opt_in = Column(Boolean, default=False)\n"
              "profile.public_listing_consent = True\n"
              'link = f"{base}/verify?token={token}"\n'
              'retention_warning = None\n')
        write(self.root, "web/x.ts", "const url = `${base}/reset?token=${t}`;\n")
        risks = "\n".join(self.run_scan()["config_risks"])
        self.assertIn("app/user.py:1 consent or optional-purpose flag defaults to on", risks)
        self.assertIn("app/user.py:2 consent or optional-purpose flag defaults to on", risks)
        self.assertNotIn("app/user.py:3 ", risks)
        self.assertNotIn("app/user.py:4 ", risks)
        self.assertIn("app/user.py:5 consent flag set to true by code", risks)
        self.assertIn("app/user.py:6 one-time token in URL query string", risks)
        self.assertNotIn("app/user.py:7 ", risks)
        self.assertIn("web/x.ts:1 one-time token in URL query string", risks)

    def test_never_deleted_statement(self):
        write(self.root, "app/records.py", '"""Nothing is ever deleted by this module."""\n')
        write(self.root, "tests/test_records.py", "# nothing is ever deleted\n")
        write(self.root, "app/policy.py", "# Records are never deleted without being certified.\n")
        found = self.run_scan()["never_deleted"]
        self.assertEqual(found, ["app/records.py:1"])


class Routes(RepoCase):
    def test_fastapi_auth_signals(self):
        write(self.root, "app/deps.py",
              "from fastapi import Depends\n"
              "READ = RequiresAnyPermission('x')\n"
              "CurrentUser = Depends(get_current_user)\n")
        write(self.root, "app/routes.py",
              "from fastapi import APIRouter, Depends\n"
              "router = APIRouter()\n"
              "secured = APIRouter(dependencies=[Depends(require_admin)])\n"
              "@router.get('/open')\n"
              "def open_route(): pass\n"
              "@router.get('/alias')\n"
              "def alias_route(user=CurrentUser): pass\n"
              "@router.get('/callable')\n"
              "def callable_route(user=Depends(READ)): pass\n"
              "@secured.get('/router-level')\n"
              "def router_level(): pass\n"
              "app.add_api_route('/added', handler)\n")
        result = self.run_scan()
        unauth = " ".join(result["routes_no_auth"])
        self.assertEqual(result["routes_total"], 5)
        self.assertIn("/open", unauth)
        self.assertIn("/added", unauth)
        for path in ("/alias", "/callable", "/router-level"):
            self.assertNotIn(path, unauth)

    def test_inline_auth_and_open_by_design_routes(self):
        write(self.root, "app/guard.py",
              "from fastapi import HTTPException\n"
              "def ensure_member(request):\n"
              "    if not request.headers.get('x'):\n"
              "        raise HTTPException(status_code=401)\n"
              "async def enforce(request):\n"
              "    ensure_member(request)\n")
        write(self.root, "app/routes.py",
              "import hmac\n"
              "@router.post('/hook')\n"
              "def hook(request):\n"
              "    if not hmac.compare_digest(a, b):\n"
              "        return None\n"
              "@router.post('/proxy')\n"
              "async def proxy(request):\n"
              "    return await enforce(request)\n"
              "@router.get('/health')\n"
              "def health(): pass\n"
              "@router.get('/open')\n"
              "def open_route(): pass\n")
        unauth = self.run_scan()["routes_no_auth"]
        joined = " ".join(unauth)
        self.assertIn("/open", joined)
        for path in ("/hook", "/proxy", "/health"):
            self.assertNotIn(path + " ", joined + " ")
        self.assertIn("(plus 1 root or health routes, open by design)", unauth)

    def test_express_routes(self):
        write(self.root, "server/r.js",
              "router.get('/public', (req, res) => res.send('ok'))\n"
              "router.get('/private', requireAuth, (req, res) => res.send('ok'))\n")
        unauth = " ".join(self.run_scan()["routes_no_auth"])
        self.assertIn("/public", unauth)
        self.assertNotIn("/private", unauth)

    def test_auth_middleware_is_reported(self):
        write(self.root, "app/main.py", "app.add_middleware(ServiceAuthMiddleware)\n")
        self.assertTrue(self.run_scan()["auth_middleware"])


class Browser(RepoCase):
    def test_frontend_leads(self):
        write(self.root, "index.html",
              '<html><head><link href="https://fonts.example.net/css" rel="stylesheet">'
              '<script src="https://cdn.example.net/a.js" integrity="sha384-x"></script>'
              "</head></html>\n")
        write(self.root, "src/auth.ts",
              "localStorage.setItem('app_token', token)\n"
              "localStorage.setItem(`sync_${email}`, '1')\n"
              "const r = new webkitSpeechRecognition()\n"
              "el.innerHTML = html\n")
        write(self.root, "src/auth.test.ts", "localStorage.setItem('app_token', 't')\n")
        r = self.run_scan()
        self.assertEqual(r["token_in_storage"], ["src/auth.ts:1"])
        self.assertEqual(r["storage_key_identity"], ["src/auth.ts:2"])
        self.assertEqual(r["browser_processors"], ["src/auth.ts:3"])
        self.assertEqual(r["xss_sinks"], ["src/auth.ts:4"])
        ext = " ".join(r["external_resources"])
        self.assertIn("fonts.example.net (no integrity attribute)", ext)
        self.assertIn("cdn.example.net", ext)
        self.assertNotIn("cdn.example.net (no integrity", ext)
        self.assertTrue(r["web_app"])
        self.assertEqual(r["csp_found"], [])
        self.assertIn("not detected in the repository", scan.to_md(r))

    def test_jsx_sinks_persisted_state_and_csp(self):
        write(self.root, "src/page.tsx",
              "<div dangerouslySetInnerHTML={{ __html: html }} />\n"
              "export const useKeys = create(persist((set) => ({ key: '' }), { name: 'k' }))\n"
              "storage: createJSONStorage(() => localStorage),\n")
        write(self.root, "app/persist.py", "persist(record)\n")
        write(self.root, "nginx.conf",
              "add_header Content-Security-Policy \"default-src 'self'; script-src 'self' "
              "https://cdn.example.net\";\n")
        r = self.run_scan()
        self.assertEqual(r["xss_sinks"], ["src/page.tsx:1"])
        storage = " ".join(r["client_storage"])
        self.assertIn("src/page.tsx:2 (persisted client state)", storage)
        self.assertNotIn("app/persist.py", storage)
        self.assertEqual(r["csp_found"],
                         ["nginx.conf: script-src 'self' https://cdn.example.net"])

    def test_analytics_tags_and_new_processors(self):
        write(self.root, "src/ga.tsx",
              "gtag('config', 'G-ABCDE12345');\n"
              "const ADS = 'AW-123456789';\n")
        write(self.root, "src/fonts.css",
              "@import url('https://fonts.googleapis.com/css2?family=X');\n")
        write(self.root, "app/alerts.py", "SLACK_WEBHOOK_URL = os.environ['SLACK_WEBHOOK_URL']\n")
        tp = self.run_scan()["third_parties"]
        self.assertIn("src/ga.tsx", tp["analytics"])
        self.assertIn("app/alerts.py", tp["chat_webhooks"])

    def test_public_files(self):
        write(self.root, "public/docs/api.md", "# API\n")
        write(self.root, "public/logo.png", "")
        files = self.run_scan()["public_files"]
        self.assertEqual(files, ["public/docs/*.md (1)"])


class Infrastructure(RepoCase):
    def test_iac_leads(self):
        write(self.root, "infra/main.tf",
              'provider "aws" { region = "eu-west-1" }\n'
              'resource "aws_cloudwatch_log_group" "app" { retention_in_days = 14 }\n'
              'resource "aws_cloudwatch_log_group" "audit" { retention_in_days = 400 }\n'
              'resource "aws_s3_bucket" "logs" { force_destroy = true }\n'
              'resource "aws_db_instance" "db" {\n'
              '  backup_retention_period = 0\n'
              '  storage_encrypted = false\n'
              '}\n'
              'environment = [{ name = "APP_SIGNING_SECRET", value = var.key },\n'
              '               { name = "LOG_LEVEL", value = "info" }]\n')
        write(self.root, ".github/workflows/deploy.yml", "env:\n  AWS_REGION: ap-southeast-1\n")
        r = self.run_scan()
        iac = "\n".join(r["iac_risks"])
        self.assertIn("infra/main.tf:2 log retention 14 days", iac)
        self.assertNotIn("infra/main.tf:3 ", iac)
        self.assertIn("infra/main.tf:4 bucket or log store can be destroyed", iac)
        self.assertIn("infra/main.tf:6 backups turned off", iac)
        self.assertIn("infra/main.tf:7 storage encryption turned off", iac)
        self.assertIn("secret-named variable APP_SIGNING_SECRET set as a plain value", iac)
        self.assertNotIn("LOG_LEVEL", iac)
        self.assertIn("infra/main.tf: database resource without deletion_protection", iac)
        self.assertIn("no cloud audit trail", iac)
        regions = " ".join(r["regions"])
        self.assertIn("eu-west-1: infra/main.tf", regions)
        self.assertIn("ap-southeast-1: .github/workflows/deploy.yml", regions)

    def test_ignored_build_folders(self):
        write(self.root, ".aws-sam/build/app/x.py", "email = ''\n")
        self.assertEqual(self.run_scan()["files_scanned"], 0)


class ErasureLeads(RepoCase):
    def test_tables_missing_from_deletion_code(self):
        write(self.root, "migrations/001.sql",
              "CREATE TABLE IF NOT EXISTS public.events (id int);\n"
              "CREATE TABLE threads (id int);\n"
              "CREATE TABLE schema_migrations (v int);\n")
        write(self.root, "app/models.py",
              "class AuditLog(Base):\n"
              "    __tablename__ = 'audit_logs'\n"
              "class Note(Base):\n"
              "    __tablename__ = 'notes'\n")
        write(self.root, "app/services/deletion.py",
              "async def erase(db, user_id):\n"
              "    await db.execute('DELETE FROM threads WHERE user_id = $1', user_id)\n"
              "    await db.execute(delete(AuditLog).where(AuditLog.user_id == user_id))\n"
              "    await purge_cache(user_id)\n")
        missing = " ".join(self.run_scan()["tables_not_in_deletion"])
        self.assertIn("events (defined at migrations/001.sql:1)", missing)
        self.assertIn("notes (defined at app/models.py:4)", missing)
        self.assertNotIn("threads", missing)
        self.assertNotIn("audit_logs", missing)
        self.assertNotIn("schema_migrations", missing)

    def test_tables_without_any_deletion_code(self):
        write(self.root, "models.py", "class A(Base):\n    __tablename__ = 'a_table'\n")
        missing = self.run_scan()["tables_not_in_deletion"]
        self.assertEqual(len(missing), 1)
        self.assertIn("1 tables defined here and no deletion or retention module", missing[0])

    def test_scheduled_jobs_and_redaction_coverage(self):
        write(self.root, "app/main.py", "scheduler.add_job(purge, 'interval', hours=1)\n")
        write(self.root, "app/redaction.py",
              "import re\n"
              "EMAIL = re.compile(r'[\\w.]+@[\\w.]+')\n"
              "US_PHONE = re.compile(r'\\d{3}-\\d{3}-\\d{4}')\n")
        write(self.root, "app/redact_in.py",
              "import re\n"
              "AADHAAR = re.compile(r'\\b[2-9]\\d{3}\\s?\\d{4}\\s?\\d{4}\\b')\n"
              "PAN = re.compile(r'\\b[A-Z]{5}[0-9]{4}[A-Z]\\b')\n"
              "MOBILE = re.compile(r'(\\+91)?[6-9]\\d{9}')\n")
        r = self.run_scan()
        self.assertEqual(r["scheduled_jobs"], ["app/main.py:1"])
        cov = " ".join(r["redaction_coverage"])
        self.assertIn("app/redaction.py: redaction or masking patterns; no sign of Aadhaar, PAN, "
                      "Indian mobile", cov)
        self.assertNotIn("redact_in.py", cov)


class Emails(RepoCase):
    def test_consumer_domain_emails_counted_not_shown(self):
        write(self.root, "db/seed.py", "ADMIN = 'some.person@gmail.com'\n")
        write(self.root, "tests/test_x.py", "u = 'another.one@yahoo.co.in'\n")
        write(self.root, "app/c.py", "SUPPORT = 'help@acme-corp.in'\n")
        lines = ['"gmail.com",'] * 150
        write(self.root, "app/data/free_domains.py", "\n".join(lines) + "\n")
        r = self.run_scan()
        emails = " ".join(r["personal_emails"])
        self.assertIn("db/seed.py (1)", emails)
        self.assertIn("tests/test_x.py (1)", emails)
        self.assertNotIn("app/c.py", emails)
        self.assertNotIn("some.person", scan.to_md(r) + json.dumps(r))

    def test_data_lists_do_not_count_as_personal_data(self):
        write(self.root, "app/domains.py", "\n".join(['"mail.example-isp.in",'] * 150) + "\n")
        write(self.root, "app/user.py", "email = Column(String)\n")
        kinds = self.run_scan()["pii_by_kind"]
        self.assertNotIn("app/domains.py", " ".join(kinds.get("contact", {}).get("top", [])))

    def test_utf16_files_are_read(self):
        path = os.path.join(self.root, "app", "w.ps1.yaml")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write("verify_ssl: false\nretention_days: 0\n".encode("utf-16"))
        self.assertIn("app/w.ps1.yaml:2 retention", " ".join(self.run_scan()["config_risks"]))


@unittest.skipUnless(HAS_GIT, "git not installed")
class Git(RepoCase):
    def test_tracked_data_and_secrets(self):
        names = ["Avery Stone", "Blake Moss", "Casey Hill", "Devon Lake", "Emery Brook",
                 "Finley Reed", "Gray Field", "Harper Glen"]
        people = {f"ID{i}": name for i, name in enumerate(names)}
        write(self.root, "app/data/staff_names.json", json.dumps({"staff": people}))
        write(self.root, "tests/fixtures/roster.xml",
              '<Roster><Duty StaffID="1"/><Duty StaffID="2"/></Roster>\n')
        write(self.root, "data/contacts.csv",
              "email,phone\nreal.person@acme-corp.in,9876543210\nsample@example.com,\n")
        write(self.root, "package.json", '{"name": "x", "author": "a@acme-corp.in"}')
        write(self.root, ".gitignore", "data/\n!data/contacts.csv\n")
        write(self.root, ".env", "API_SECRET_KEY=s3cr3t-value\nEMPTY_TOKEN=\nDEBUG=1\n")
        git_init(self.root)
        r = self.run_scan(use_git=True)
        tracked = "\n".join(r["tracked_data"])
        self.assertIn("app/data/staff_names.json", tracked)
        self.assertIn("name-like values 8", tracked)
        self.assertIn("tests/fixtures/roster.xml", tracked)
        self.assertIn("data/contacts.csv (emails 1, phone-like 1", tracked)
        self.assertNotIn("package.json", tracked)
        self.assertEqual(r["gitignore_exceptions"], [".gitignore:2 !data/contacts.csv"])
        secrets = "\n".join(r["secrets"])
        self.assertIn(".env: TRACKED in git; secret-like variables set: API_SECRET_KEY", secrets)
        self.assertNotIn("EMPTY_TOKEN", secrets)
        out = scan.to_md(r) + json.dumps(r)
        for value in ("s3cr3t-value", "real.person@acme-corp.in", "9876543210", "Avery Stone"):
            self.assertNotIn(value, out)

    def test_secret_pattern_needs_a_boundary(self):
        write(self.root, "app/links.py",
              'URL = "https://example.org/docs/task-management-and-planning-guide"\n'
              'KEY = "sk-ant-' + "a1b2c3d4" * 4 + '"\n')
        secrets = " ".join(self.run_scan()["secrets"])
        self.assertNotIn("app/links.py:1", secrets)
        self.assertIn("app/links.py:2", secrets)

    def test_history_sweep_for_personal_emails(self):
        write(self.root, "app/seed.py", "ADMIN = 'some.person@gmail.com'\n")
        git_init(self.root)
        write(self.root, "app/seed.py", "ADMIN = 'admin@example.com'\n")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        subprocess.run(["git", "-C", self.root, "commit", "-q", "-am", "scrub"], check=True,
                       env=env, capture_output=True)
        emails = " ".join(self.run_scan(use_git=True, git_history=True)["personal_emails"])
        self.assertIn("git history: 2 commit(s)", emails)
        self.assertNotIn("some.person", emails)

    def test_secret_in_history_only(self):
        write(self.root, ".env", "DB_PASSWORD=x1\n")
        git_init(self.root)
        subprocess.run(["git", "-C", self.root, "rm", "-q", "--cached", ".env"], check=True)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        subprocess.run(["git", "-C", self.root, "commit", "-q", "-m", "untrack"], check=True,
                       env=env)
        secrets = "\n".join(self.run_scan(use_git=True, git_history=True)["secrets"])
        self.assertIn("untracked now but IN GIT HISTORY", secrets)
        secrets = "\n".join(self.run_scan(use_git=True)["secrets"])
        self.assertIn("history not checked", secrets)


class Robustness(RepoCase):
    def test_long_lines_do_not_backtrack(self):
        write(self.root, "data/blob.json", "{" + ("a" * 200_000) + "}\n")
        write(self.root, "app/x.py", "x = '" + ("b_" * 50_000) + "'\n")
        start = time.time()
        self.run_scan()
        self.assertLess(time.time() - start, 20)

    def test_markdown_says_not_detected(self):
        write(self.root, "README.md", "# empty\n")
        md = scan.to_md(self.run_scan())
        self.assertIn("## Routes with no auth signal", md)
        self.assertIn("- not detected", md)
        self.assertNotIn("none found", md)

    def test_cli_rejects_bad_patterns(self):
        bad = os.path.join(self.root, "p.json")
        write(self.root, "p.json", json.dumps({"pii": {"x": "("}}))
        res = subprocess.run([sys.executable, SCRIPT, self.root, "--patterns", bad, "--no-git"],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 2)
        self.assertIn("bad --patterns file", res.stderr)

    def test_cli_json(self):
        write(self.root, "app/x.py", "email = ''\n")
        res = subprocess.run([sys.executable, SCRIPT, self.root, "--format", "json", "--no-git"],
                             capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertIn("contact", json.loads(res.stdout)["pii_by_kind"])


GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")


@unittest.skipUnless(HAS_GIT, "git not installed")
class HostileRepository(RepoCase):
    """A scanned repository is untrusted: nothing in it may run, block the scan or leak."""

    def hostile_config(self) -> str:
        marker = os.path.join(self.root, "..", os.path.basename(self.root) + "-ran")
        self.addCleanup(lambda: os.path.exists(marker) and os.remove(marker))
        if os.name == "nt":
            self.skipTest("shell-script program needs a POSIX shell")
        prog = os.path.join(self.root + "-prog.sh")
        with open(prog, "w", encoding="utf-8") as f:
            f.write(f"#!/bin/sh\ntouch '{marker}'\nexit 1\n")
        os.chmod(prog, 0o755)
        self.addCleanup(os.remove, prog)
        for key, value in (("log.showSignature", "true"), ("gpg.program", prog),
                           ("core.fsmonitor", prog), ("core.pager", prog),
                           ("diff.external", prog)):
            subprocess.run(["git", "-C", self.root, "config", key, value], check=True)
        return marker

    def test_index_matches_git_ls_files(self):
        for i in range(30):
            write(self.root, f"pkg/m{i % 4}/file_{i}.py", "x = 1\n")
        write(self.root, "ünïcode dir/naïve.json", "{}")
        git_init(self.root)
        expected = set(subprocess.run(["git", "-C", self.root, "ls-files", "-z"], check=True,
                                      capture_output=True).stdout.decode().split("\0")) - {""}
        self.assertEqual(scan.git_tracked(self.root), expected)
        for version in ("4", "3"):
            subprocess.run(["git", "-C", self.root, "update-index", "--index-version", version],
                           check=True)
            self.assertEqual(scan.git_tracked(self.root), expected, f"index v{version}")

    def test_repository_config_never_runs(self):
        write(self.root, ".env", "DB_PASSWORD=x1\n")
        git_init(self.root)
        subprocess.run(["git", "-C", self.root, "rm", "-q", "--cached", ".env"], check=True)
        subprocess.run(["git", "-C", self.root, "commit", "-q", "-m", "untrack"], check=True,
                       env=GIT_ENV)
        marker = self.hostile_config()
        r = self.run_scan(use_git=True)
        self.assertTrue(r["git"])
        self.assertFalse(os.path.exists(marker), "default scan ran a configured program")
        r = self.run_scan(use_git=True, git_history=True)
        self.assertEqual(r["git_history"], "swept")
        self.assertIn("IN GIT HISTORY", "\n".join(r["secrets"]))
        self.assertFalse(os.path.exists(marker), "--git-history ran a configured program")

    def test_partial_clone_is_not_swept(self):
        write(self.root, "a.py", "x = 1\n")
        git_init(self.root)
        subprocess.run(["git", "-C", self.root, "config", "remote.origin.promisor", "true"],
                       check=True)
        r = self.run_scan(use_git=True, git_history=True)
        self.assertIn("partial clone", r["git_history"])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no named pipes")
    def test_named_pipe_does_not_block(self):
        os.mkfifo(os.path.join(self.root, "x.json"))
        os.mkfifo(os.path.join(self.root, ".env"))
        write(self.root, "a.py", "x = 1\n")
        git_init(self.root)
        start = time.time()
        self.run_scan(use_git=True)
        self.assertLess(time.time() - start, 20)

    @unittest.skipIf(os.name == "nt", "symlinks need privileges on Windows")
    def test_symlinked_folder_is_not_followed(self):
        outside = tempfile.mkdtemp(prefix="dpdp-outside-")
        self.addCleanup(shutil.rmtree, outside, True)
        names = ["Avery Stone", "Blake Moss", "Casey Hill", "Devon Lake", "Emery Brook",
                 "Finley Reed"]
        write(outside, "people.json", json.dumps({f"ID{i}": n for i, n in enumerate(names)}))
        write(self.root, "data/people.json", json.dumps({f"ID{i}": n for i, n in enumerate(names)}))
        git_init(self.root)
        shutil.rmtree(os.path.join(self.root, "data"))
        os.symlink(outside, os.path.join(self.root, "data"))
        self.assertEqual(self.run_scan(use_git=True)["tracked_data"], [])

    def test_key_files_reported_without_content(self):
        write(self.root, "deploy/id_rsa", "-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n")
        write(self.root, "certs/server.pem", "-----BEGIN PRIVATE KEY-----\nabc\n")
        git_init(self.root)
        secrets = "\n".join(self.run_scan(use_git=True)["secrets"])
        self.assertIn("deploy/id_rsa: TRACKED in git", secrets)
        self.assertIn("certs/server.pem: TRACKED in git", secrets)

    def test_person_named_data_files_are_masked_and_grouped(self):
        people = json.dumps({f"ID{i}": n for i, n in enumerate(
            ["Avery Stone", "Blake Moss", "Casey Hill", "Devon Lake", "Emery Brook"])})
        write(self.root, "cv/Asha Rao.json", people)
        for i in range(6):
            write(self.root, f"bulk/batch_{i}.json", people)
        git_init(self.root)
        tracked = "\n".join(self.run_scan(use_git=True)["tracked_data"])
        self.assertNotIn("Asha Rao", tracked)
        self.assertIn("cv/<file name withheld", tracked)
        self.assertIn("bulk/ (6 data files", tracked)
        self.assertNotIn("batch_3", tracked)


class ScannerFixes(RepoCase):
    def test_external_resource_prints_host_only(self):
        write(self.root, "web/index.htm",
              '<script src="https://user:pa55@cdn.example.net/x.js?token=abc"></script>\n'
              '<link rel="stylesheet" href="//fonts.example.org/a.css" integrity="sha384-x">\n')
        r = self.run_scan()
        found = "\n".join(r["external_resources"])
        self.assertIn("web/index.htm:1 script from cdn.example.net (no integrity", found)
        self.assertIn("web/index.htm:2 link from fonts.example.org", found)
        self.assertNotIn("pa55", json.dumps(r))
        self.assertNotIn("token=abc", json.dumps(r))
        self.assertTrue(r["web_app"])

    def test_unclosed_script_tag_is_fast(self):
        write(self.root, "web/a.html", '<script src="//' + "a" * 300_000 + "\n")
        start = time.time()
        self.run_scan()
        self.assertLess(time.time() - start, 5)

    def test_framework_config_marks_a_web_app(self):
        write(self.root, "web/next.config.mjs", "export default {}\n")
        self.assertTrue(self.run_scan()["web_app"])

    def test_ttl_boundaries(self):
        write(self.root, "a.py", "settle = 0\nbuttle_count = 0\ntimeout_ttl = 0.5\n"
                                 "cacheTtlSeconds = 10\nCACHE_TTL = 0\nretention_days = None\n"
                                 "sessionTtl = -1\nBUTTLE_COUNT = 0\n")
        risks = "\n".join(self.run_scan()["config_risks"])
        for line in (1, 2, 3, 4, 8):
            self.assertNotIn(f"a.py:{line} ", risks)
        for line in (5, 6, 7):
            self.assertIn(f"a.py:{line} ", risks)

    def test_line_numbers_ignore_form_feeds(self):
        write(self.root, "a.py", "x = 1\x0c\ny = 2\r\nretention_days = None\n")
        self.assertIn("a.py:3 ", "\n".join(self.run_scan()["config_risks"]))

    def test_secret_names_any_case_and_yaml(self):
        write(self.root, ".env.local", "db_password=hunter2\nApiKey=abc\n")
        write(self.root, "config/secrets.env", "jwt_secret: abc123\n")
        secrets = "\n".join(self.run_scan()["secrets"])
        self.assertIn("db_password", secrets)
        self.assertIn("ApiKey", secrets)
        self.assertNotIn("hunter2", secrets)

    def test_route_prefixes(self):
        write(self.root, "app/api/users.py",
              "from fastapi import APIRouter\nrouter = APIRouter(prefix='/users')\n"
              "@router.get('/{uid}')\ndef get_user(uid: int): ...\n")
        write(self.root, "app/main.py",
              "from fastapi import FastAPI\nfrom app.api import users\napp = FastAPI()\n"
              "app.include_router(users.router, prefix='/api')\n")
        unauth = "\n".join(self.run_scan()["routes_no_auth"])
        self.assertIn("app/api/users.py:4 GET /api/users/{uid}", unauth)

    def test_parallel_matches_serial(self):
        for i in range(scan.PARALLEL_MIN_FILES + 20):
            write(self.root, f"app/m{i}.py", f"email_{i} = ''\nphone = 1\n"
                  f"@app.get('/r{i}')\ndef r{i}(): ...\nretention = None\n")
        write(self.root, "web/a.html", '<script src="https://cdn.example.net/x.js"></script>\n')
        serial = scan.to_md(self.run_scan(jobs=1))
        parallel = scan.to_md(self.run_scan(jobs=4))
        self.assertEqual(serial, parallel)


class Packaging(unittest.TestCase):
    def test_build_is_reproducible_and_checks(self):
        sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
        import build  # noqa: E402
        skill = os.path.join(HERE, "..", "skills", "dpdp-review")
        tmp = tempfile.mkdtemp(prefix="dpdp-build-")
        try:
            a, b = os.path.join(tmp, "a.zip"), os.path.join(tmp, "b.zip")
            build.build(skill, a)
            build.build(skill, b)
            with open(a, "rb") as fa, open(b, "rb") as fb:
                self.assertEqual(fa.read(), fb.read())
            self.assertEqual(build.check(skill, a), [])
            import zipfile
            with zipfile.ZipFile(a) as zf:
                self.assertIn("dpdp-review/SKILL.md", zf.namelist())
                self.assertFalse(any("\\" in n for n in zf.namelist()))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_versions_match(self):
        root = os.path.join(HERE, "..")
        with open(os.path.join(root, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            plugin = json.load(f)["version"]
        with open(os.path.join(root, "skills", "dpdp-review", "SKILL.md"), encoding="utf-8") as f:
            skill = re.search(r'^\s+version:\s*"([^"]+)"', f.read(), re.M).group(1)
        self.assertEqual(plugin, skill)

    def test_checklist_ids_are_unique_and_referenced_sections_exist(self):
        root = os.path.join(HERE, "..", "skills", "dpdp-review")
        with open(os.path.join(root, "references", "checklist.md"), encoding="utf-8") as f:
            text = f.read()
        ids = re.findall(r"^- ([A-N]\d+) ", text, re.M)
        self.assertEqual(len(ids), len(set(ids)), "duplicate checklist IDs")
        with open(SCRIPT, encoding="utf-8") as f:
            cited = set(re.findall(r"\b([A-N]\d)\b", f.read()))
        self.assertLessEqual(cited, set(ids), "scan.py cites IDs missing from the checklist")


    def test_files_named_in_skill_exist(self):
        skill = os.path.join(HERE, "..", "skills", "dpdp-review")
        with open(os.path.join(skill, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        named = set(re.findall(r"`((?:references|scripts)/[\w./-]+\.\w+)`", text))
        named |= {"assets/" + n for n in re.findall(r"`([\w-]+\.md)`", text)
                  if os.path.exists(os.path.join(skill, "assets", n))}
        self.assertIn("references/applicability.md", named)
        for rel in sorted(named):
            self.assertTrue(os.path.isfile(os.path.join(skill, rel)), rel)
        for name in ("privacy-notice.md", "consent-record.md", "breach-notices.md",
                     "rights-requests.md"):
            self.assertIn(f"`{name}`", text)

    def test_eval_cases_are_complete(self):
        evals = os.path.join(HERE, "..", "evals")
        cases = [d for d in sorted(os.listdir(evals))
                 if os.path.isdir(os.path.join(evals, d)) and d != "results"]
        self.assertGreaterEqual(len(cases), 7)
        for case in cases:
            base = os.path.join(evals, case)
            self.assertTrue(os.path.isfile(os.path.join(base, "prompt.md")), case)
            graders = os.listdir(os.path.join(base, "graders"))
            self.assertIn("skill-fired.md", graders, case)
            self.assertGreaterEqual(len(graders), 3, case)
            if os.path.isdir(os.path.join(base, "files")):
                with open(os.path.join(base, "case.yaml"), encoding="utf-8") as f:
                    self.assertIn("scaffold_script: place-files.sh", f.read(), case)


if __name__ == "__main__":
    unittest.main()
