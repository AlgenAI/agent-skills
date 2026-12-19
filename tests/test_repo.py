"""Repository-wide checks, run for every skill in skills/: packaging, versions, checklists, stack
notes, files named in SKILL.md, shared code copies, the pre-release preflight, and eval cases.
Standard library only: python3 -m unittest."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILLS = os.path.join(ROOT, "skills")
SKILL_NAMES = sorted(n for n in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, n, "SKILL.md")))
SCANNER_SKILLS = [n for n in SKILL_NAMES if os.path.isfile(os.path.join(SKILLS, n, "scripts", "scan.py"))]
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import build  # noqa: E402
import preflight  # noqa: E402
import sync_shared  # noqa: E402


def read(*parts: str) -> str:
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def skill_version(name: str) -> str:
    return re.search(r'^\s+version:\s*"([^"]+)"', read(SKILLS, name, "SKILL.md"), re.M).group(1)


class Skills(unittest.TestCase):
    def test_there_are_skills(self):
        self.assertIn("dpdp-review", SKILL_NAMES)
        self.assertIn("gdpr-review", SKILL_NAMES)

    def test_preflight_passes(self):
        self.assertEqual(preflight.main([]), 0, "run python3 scripts/preflight.py for details")

    def test_preflight_catches_the_grade_d_patterns(self):
        """The text that cost dpdp-review 1.2.0 its directory grade must fail preflight."""
        tmp = tempfile.mkdtemp(prefix="preflight-")
        try:
            skill = os.path.join(tmp, "bad-skill")
            os.makedirs(os.path.join(skill, "scripts"))
            with open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write('---\nname: bad-skill\ndescription: A test skill.\nmetadata:\n'
                        '  author: test\n  version: "1.0.0"\n  tags: "test"\n---\n\n'
                        "Report each key file (id_rsa, .pem) found.\n"
                        "Never run aws secretsmanager get-secret-value.\n")
            with open(os.path.join(skill, "scripts", "x.py"), "w", encoding="utf-8") as f:
                f.write("# subprocess.run(..., capture_output=True) is not content capture.\n")
            problems = preflight.check_skill(skill)
            self.assertTrue(any("SKILL.md:10: key-files" in p for p in problems), problems)
            self.assertTrue(any("scripts/x.py:1: starts-programs" in p for p in problems), problems)
            self.assertTrue(any("SKILL.md:11: cloud-commands-in-skill-md" in p for p in problems),
                            problems)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_build_is_reproducible_and_checks(self):
        tmp = tempfile.mkdtemp(prefix="skill-build-")
        try:
            for name in SKILL_NAMES:
                skill = os.path.join(SKILLS, name)
                a, b = os.path.join(tmp, f"{name}-a.zip"), os.path.join(tmp, f"{name}-b.zip")
                build.build(skill, a)
                build.build(skill, b)
                with open(a, "rb") as fa, open(b, "rb") as fb:
                    self.assertEqual(fa.read(), fb.read(), name)
                self.assertEqual(build.check(skill, a), [], name)
                with zipfile.ZipFile(a) as zf:
                    self.assertIn(f"{name}/SKILL.md", zf.namelist())
                    self.assertIn(f"{name}/LICENSE", zf.namelist())
                    self.assertFalse(any("\\" in n for n in zf.namelist()))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_versions_are_recorded(self):
        """The plugin version numbers repository releases; each skill has its own version, and
        both appear in the changelog."""
        plugin = json.loads(read(ROOT, ".claude-plugin", "plugin.json"))["version"]
        changelog = read(ROOT, "CHANGELOG.md")
        first = re.search(r"^## (\d+\.\d+\.\d+)", changelog, re.M).group(1)
        self.assertEqual(plugin, first, "plugin.json version must be the newest changelog entry")
        top = changelog.split("\n## ")[1]
        for name in SKILL_NAMES:
            self.assertIn(f"{name} {skill_version(name)}", top,
                          f"the newest changelog entry must name {name} {skill_version(name)}")

    def test_shared_code_copies_match(self):
        self.assertTrue(sync_shared.targets())
        for src, dst in sync_shared.targets():
            self.assertEqual(sync_shared.differences(src, dst), [],
                             f"{dst} differs from {src}: run python3 scripts/sync_shared.py")

    def test_checklist_ids_are_unique_and_cover_the_scanner(self):
        cited = set()
        for dirpath, _, names in os.walk(os.path.join(ROOT, "shared", "privacy_scan")):
            for name in names:
                if name.endswith(".py"):
                    cited |= set(re.findall(r"\b([A-N]\d)\b", read(dirpath, name)))
        self.assertGreater(len(cited), 20)
        for name in SKILL_NAMES:
            text = read(SKILLS, name, "references", "checklist.md")
            ids = re.findall(r"^- ([A-N]\d+) ", text, re.M)
            self.assertEqual(len(ids), len(set(ids)), f"{name}: duplicate checklist IDs")
            if name in SCANNER_SKILLS:
                self.assertLessEqual(cited, set(ids),
                                     f"{name}: the scanner cites IDs missing from the checklist")
            for doc in ("SKILL.md", os.path.join("references", "report-template.md")):
                used = set(re.findall(r"\b([A-N]\d{1,2})\b", read(SKILLS, name, doc)))
                self.assertLessEqual(used, set(ids), f"{name}/{doc} cites unknown IDs")

    def test_stack_notes_are_listed_and_complete(self):
        for name in SKILL_NAMES:
            stacks = os.path.join(SKILLS, name, "references", "stacks")
            if not os.path.isdir(stacks):
                continue
            listed = set(re.findall(r"`([\w-]+\.md)`", read(stacks, "README.md")))
            on_disk = {n for n in os.listdir(stacks) if n.endswith(".md") and n != "README.md"}
            self.assertEqual(listed, on_disk, name)
            for note in on_disk:
                text = read(stacks, note)
                for heading in ("## Where authentication lives", "## Where personal data hides",
                                "## What the scanner sees, and misses", "## Fix shapes"):
                    self.assertIn(heading, text, f"{name}/{note}")

    def test_files_named_in_skill_exist(self):
        for name in SKILL_NAMES:
            skill = os.path.join(SKILLS, name)
            text = read(skill, "SKILL.md")
            named = set(re.findall(r"`((?:references|scripts|assets)/[\w./-]+\.\w+)`", text))
            assets = os.path.join(skill, "assets")
            on_disk = set(os.listdir(assets)) if os.path.isdir(assets) else set()
            named |= {"assets/" + n for n in re.findall(r"`([\w-]+\.md)`", text) if n in on_disk}
            self.assertIn("references/applicability.md", named, name)
            for rel in sorted(named):
                self.assertTrue(os.path.isfile(os.path.join(skill, rel)), f"{name}: {rel}")
            for asset in sorted(on_disk):
                self.assertIn(f"`{asset}`", text, f"{name}: SKILL.md does not list assets/{asset}")

    def test_scanner_runs_for_each_skill_with_its_profile(self):
        for name in SCANNER_SKILLS:
            script = os.path.join(SKILLS, name, "scripts", "scan.py")
            out = subprocess.run([sys.executable, "-I", script, ROOT, "--format", "md", "--no-git"],
                                 capture_output=True, text=True, check=True).stdout
            law = name.split("-")[0].upper()
            self.assertTrue(out.startswith(f"# {law} scan"), f"{name}: {out[:60]!r}")
            listed = subprocess.run([sys.executable, script, "--list-detectors"],
                                    capture_output=True, text=True, check=True).stdout
            self.assertIn("nextjs: Next.js", listed)


class Evals(unittest.TestCase):
    def test_eval_cases_are_complete(self):
        evals = os.path.join(ROOT, "evals")
        cases = [d for d in sorted(os.listdir(evals))
                 if os.path.isdir(os.path.join(evals, d)) and d != "results"]
        self.assertGreaterEqual(len(cases), 7)
        tagged = {name: 0 for name in SKILL_NAMES}
        for case in cases:
            base = os.path.join(evals, case)
            prompt = read(base, "prompt.md")
            graders = os.listdir(os.path.join(base, "graders"))
            self.assertIn("skill-fired.md", graders, case)
            self.assertGreaterEqual(len(graders), 3, case)
            if os.path.isdir(os.path.join(base, "files")):
                self.assertIn("scaffold_script: place-files.sh", read(base, "case.yaml"), case)
            tags = re.search(r"^tags:\s*\[([^\]]*)\]", prompt, re.M)
            self.assertIsNotNone(tags, f"{case}: prompt.md needs tags: [<skill>]")
            for tag in (t.strip() for t in tags.group(1).split(",")):
                self.assertIn(tag, tagged, f"{case}: unknown skill tag {tag!r}")
                tagged[tag] += 1
                self.assertIn(tag, read(base, "graders", "skill-fired.md"), case)
        for name, count in tagged.items():
            self.assertGreaterEqual(count, 5, f"{name} needs behavioural eval cases")


if __name__ == "__main__":
    unittest.main()
