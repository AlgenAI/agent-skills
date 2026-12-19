"""Tests for the HTML report renderer (shared/report_html), run through dpdp-review's
scripts/render_report.py. Standard library only: python3 -m unittest.

A report quotes code from the repository it reviewed, so several cases feed hostile text and
check that the page escapes it, runs no script and loads nothing from the network. The rest pin
how the template's shapes (finding headings, Status lines, Medium and Low tables, Changes since,
the data-flow diagram) turn into the page.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "skills", "dpdp-review", "scripts")
sys.path.insert(0, SCRIPTS)

from report_html import render  # noqa: E402
from report_html.flowchart import to_svg  # noqa: E402
from report_html.render import render_with_notes  # noqa: E402

# What the page itself is built from (svg and its parts are the logo and the diagram). Anything
# else would have come from the report.
ALLOWED_TAGS = {"html", "head", "meta", "title", "style", "body", "header", "main", "footer", "div",
                "h1", "h2", "h3", "h4", "h5", "h6", "nav", "aside", "section", "article", "span",
                "p", "a", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td", "code",
                "pre", "strong", "em", "blockquote", "hr", "details", "summary", "dl", "dt", "dd",
                "b", "wbr", "figure", "figcaption",
                "svg", "g", "line", "circle", "text", "tspan", "rect", "path", "polygon"}

REPORT = """# DPDP Compliance Review: shop (web, api), 2026-12-19

Repositories: web, api · Branch: `main` · Commit: `4f2a9c1`

> Engineering review. Not legal advice.

## Summary

| Severity | Count | Main themes |
|---|---|---|
| Critical | 1 | tokens in logs |
| High | 2 (1 possible, if tracing is on) | erasure |
| Medium | 2 | |
| Low | 0 | |

## Changes since 2026-11-02

| ID | Status | Was | Now | Note |
|---|---|---|---|---|
| M3-1 | re-rated | Medium | High | open questions remain |
| C2-1 | new | | Medium | |

## Findings

### [CRITICAL] C6-1 Tokens written to logs (api)
- Status: still open
- Evidence: `api/middleware/request_logging.py:42` - `log.info(f"{request.headers}")`
- Root cause: `log_request()` dumps every header, including
  `Authorization`, at INFO level.

### [HIGH; CRITICAL if `TRACE` is on in production] M3-1 Prompts sent to tracing
- Status: re-rated from Medium
- Quote: <script>alert(1)</script> and <img src=x onerror=alert(2)>
- Code: `<svg onload=alert(3)>`
- Links: [bad](javascript:alert(4)) [data](data:text/html,x) [ok](https://example.com/?a=1&b=2)
- Evidence:
  - `agent/tracing.py:18`

### Medium findings

| ID | Status | Repo | Ticket | Root cause | Fix |
|---|---|---|---|---|---|
| C2-1 | new | api | Export has no access log | `api/routes/export.py:15` | WP2 |
| C4-1 | open | infra | Log group kept forever | `infra/logs.tf:8` | WP3 |

## Personal data map

| Data | Where | Erased when |
|---|---|---|
| Phone | `users.phone` | never \\| unclear |

```mermaid
flowchart LR
  user[User] --> web[Web app] --> api[API]
  api --> db[(Database)]
  erase[Erasure job] -. not reached .-> vec[(Vector store)]
  api -->|prompts| vec
```

## Fix plan

1. WP1 redact headers, closes C6-1 and M3-1
   - with a test

| WP | Closes |
|---|---|
| WP1 | C6-1, M3-1 |

**Which work packages should I implement?** (Nothing is changed until you say which.)
"""


class Render(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page, cls.notes = render_with_notes(REPORT, "dpdp-review", "9.9.9")
        cls.body = cls.page.split("<body>", 1)[1]

    def test_no_markup_from_the_report_survives(self):
        tags, attrs = set(), set()

        class Collect(HTMLParser):
            def handle_starttag(self, tag, attributes):
                tags.add(tag)
                attrs.update(name for name, _ in attributes)

        Collect().feed(self.page)
        self.assertLessEqual(tags, ALLOWED_TAGS, tags - ALLOWED_TAGS)
        self.assertFalse([a for a in attrs if a.startswith("on")], attrs)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", self.body)
        self.assertIn("<code>&lt;svg onload=alert(3)&gt;</code>", self.body)

    def test_page_has_no_script_and_loads_nothing(self):
        self.assertNotRegex(self.page, r"<script|<link|<iframe|<object|<embed|<img|@import|url\(")
        self.assertIn("default-src 'none'", self.page)
        for s in re.findall(r"\b(?:src|href)=\"([^\"]*)\"", self.page):
            self.assertRegex(s, r"^(#|https?:|mailto:)", s)

    def test_only_safe_links_are_kept(self):
        links = re.findall(r'<a [^>]*href="([^"]+)"', self.body)
        self.assertIn("https://example.com/?a=1&amp;b=2", links)
        self.assertFalse([h for h in links if not re.match(r"^(#|https?:|mailto:)", h)])

    def test_findings_become_cards_with_anchors_and_fields(self):
        self.assertIn('<article class="finding f-critical" id="f-c6-1">', self.body)
        self.assertIn('<a class="fid" href="#f-c6-1">C6-1</a>', self.body)
        self.assertIn('<span class="cond">CRITICAL if <code>TRACE</code> is on in production'
                      "</span>", self.body)
        self.assertIn("<dt>Root cause</dt><dd><code>log_request()</code> dumps every header, "
                      "including <code>Authorization</code>, at INFO level.</dd>", self.body)
        # A label with nothing after it keeps its sub-list.
        self.assertIn('<dt>Evidence</dt><dd><ul><li><code class="loc">agent/<wbr>tracing.py:<wbr>18'
                      "</code></li></ul></dd>", self.body)

    def test_status_lines_become_badges(self):
        self.assertIn('<span class="status st-open">still open</span>', self.body)
        self.assertIn('<span class="status st-changed">re-rated</span><span class="stnote">'
                      "from Medium</span>", self.body)
        self.assertNotIn("<dt>Status</dt>", self.body)
        # Status badges only in Status columns: "open questions" in a note stays text.
        self.assertIn("<td>open questions remain</td>", self.body)

    def test_medium_table_becomes_compact_cards(self):
        self.assertEqual(self.body.count('class="finding f-medium compact"'), 2)
        self.assertIn('<span class="status st-new">new</span>', self.body)
        self.assertIn("<h3>Export has no access log</h3>", self.body)
        self.assertIn('<span class="kv"><b>Repo</b> api</span>', self.body)
        self.assertIn('<span class="kv"><b>Root cause</b> <code class="loc">', self.body)

    def test_finding_ids_link_from_other_sections(self):
        self.assertIn('<td><a class="idref" href="#f-c6-1">C6-1</a>, '
                      '<a class="idref" href="#f-m3-1">M3-1</a></td>', self.body)
        self.assertIn('closes <a class="idref" href="#f-c6-1">C6-1</a>', self.body)

    def test_paths_break_only_after_slash_and_colon(self):
        self.assertIn('<code class="loc">api/<wbr>middleware/<wbr>request_logging.py:<wbr>42</code>',
                      self.body)

    def test_masked_values_are_not_emphasis(self):
        page = render("# R\n\n- Where: account ****3874, region x, **not in code**, card ****1111\n",
                      "dpdp-review", "9.9.9")
        self.assertIn("account ****3874, region x, <strong>not in code</strong>, card ****1111",
                      page)

    def test_summary_tiles_link_and_count(self):
        tiles = re.findall(r'class="tile tile-(\w+)"(?: href="(#[^"]+)")?><span class="n">(\d+)',
                           self.body)
        self.assertEqual(tiles, [("critical", "#f-c6-1", "1"), ("high", "#f-m3-1", "2"),
                                 ("medium", "#f-c2-1", "2"), ("low", "", "0")])
        self.assertIn("(1 possible, if tracing is on)", self.body)
        self.assertNotRegex(self.body, r"\d\s*%")

    def test_mismatched_summary_is_noted(self):
        self.assertEqual(self.notes, ["the summary gives 2 high finding(s); the report has 1 high "
                                      "finding card(s) or table rows"])

    def test_title_metadata_and_toc(self):
        self.assertIn("<title>DPDP Compliance Review: shop (web, api), 2026-12-19</title>", self.page)
        self.assertIn("<h1>shop (web, api)</h1>", self.body)
        self.assertIn("<span><b>Commit</b> <code>4f2a9c1</code></span>", self.body)
        self.assertIn("<span><b>Date</b> 2026-12-19</span>", self.body)
        self.assertIn('<a class="sub" href="#f-c2-1">Medium <b>2</b></a>', self.body)
        self.assertIn('<aside class="notice"><p>Engineering review. Not legal advice.</p>', self.body)
        self.assertIn("<td>never | unclear</td>", self.body)
        self.assertNotIn("Which work packages", self.body)
        self.assertIn("by dpdp-review 9.9.9", self.body)

    def test_diagram_is_drawn_as_static_svg(self):
        self.assertIn('<figure class="diagram"><div class="svg"><svg', self.body)
        self.assertIn(">Vector store</tspan>", self.body)
        self.assertIn('stroke-dasharray="5 4"', self.body)
        self.assertIn(">not reached</tspan>", self.body)
        self.assertIn("<summary>Mermaid source</summary>", self.body)

    def test_duplicate_ids_are_noted(self):
        _, notes = render_with_notes("## Findings\n\n### [LOW] C2 One\n- Fix: a\n\n"
                                     "### [LOW] C2 Two\n- Fix: b\n")
        self.assertTrue(any("C2 is used more than once" in n for n in notes), notes)

    def test_output_is_deterministic(self):
        self.assertEqual(self.page, render(REPORT, "dpdp-review", "9.9.9"))


class Flowchart(unittest.TestCase):
    def test_labels_are_escaped(self):
        svg = to_svg('flowchart TD\n  a["<script>x</script>"] --> b{ok?}')
        self.assertIn("&lt;script&gt;", svg)
        self.assertNotIn("<script", svg)

    def test_unsupported_syntax_falls_back_to_source(self):
        self.assertIsNone(to_svg("sequenceDiagram\n  a->>b: hi"))
        self.assertIsNone(to_svg("flowchart LR\n  a --> b\n  a & b --> c"))
        page, notes = render_with_notes("## Map\n\n```mermaid\nsequenceDiagram\n  a->>b: hi\n```\n")
        self.assertIn("<pre><code>sequenceDiagram", page)
        self.assertTrue(notes)

    def test_layout_keeps_edges_out_of_unrelated_boxes(self):
        # mail feeds api two columns away; it moves next to api instead of crossing web's column.
        svg = to_svg("flowchart LR\n  user[User] --> web[Web] --> api[API]\n  mail[Mailbox] --> api\n"
                     "  api -->|Graph sendMail| m365[Microsoft 365]")
        xs = {m.group(2): float(m.group(1)) for m in
              re.finditer(r'<text text-anchor="middle"[^>]*><tspan x="([\d.]+)"[^>]*>([^<]+)<', svg)}
        self.assertEqual(xs["Mailbox"], xs["Web"])
        # Labels are drawn after every box, so no box covers them, on the edge's flat end.
        self.assertGreater(svg.index(">Graph sendMail<"), svg.index(">Microsoft 365<"))
        self.assertLess(xs["API"], xs["Graph sendMail"])
        self.assertLess(xs["Graph sendMail"], xs["Microsoft 365"])

    def test_long_edges_route_through_gaps(self):
        svg = to_svg("flowchart LR\n  a[A] --> b[B] --> c[C] --> d[D]\n  a --> d")
        paths = re.findall(r'<path d="([^"]+)" fill="none"', svg)
        self.assertEqual(len(paths), 4)
        self.assertEqual(max(p.count("C") for p in paths), 3)  # one curve per gap crossed

    def test_cycles_and_subgraphs(self):
        svg = to_svg("graph TB\n  subgraph s [Group]\n  a --> b\n  end\n  b --> a\n"
                     "  style a fill:#f00")
        self.assertIsNotNone(svg)
        self.assertEqual(svg.count("<rect"), 2)


class Cli(unittest.TestCase):
    def run_cli(self, script_dir: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-I", os.path.join(script_dir, "render_report.py"),
                               *args], capture_output=True, text=True, check=False)

    def test_each_skill_renders_and_never_overwrites_silently(self):
        for skill in ("dpdp-review", "gdpr-review"):
            with tempfile.TemporaryDirectory() as tmp:
                src = os.path.join(tmp, "report.md")
                with open(src, "w", encoding="utf-8") as f:
                    f.write(REPORT)
                scripts = os.path.join(ROOT, "skills", skill, "scripts")
                r = self.run_cli(scripts, src)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("note: the summary gives 2 high", r.stderr)
                out = os.path.join(tmp, "report.html")
                with open(out, encoding="utf-8") as f:
                    self.assertIn(f"by {skill} ", f.read())
                self.assertEqual(sorted(os.listdir(tmp)), ["report.html", "report.md"])
                again = self.run_cli(scripts, src)
                self.assertEqual(again.returncode, 2)
                self.assertIn("--force", again.stderr)
                self.assertEqual(self.run_cli(scripts, src, "--force").returncode, 0)
                self.assertEqual(self.run_cli(scripts, src, "-o", src).returncode, 2)

    def test_warns_inside_a_git_working_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, ".git"))
            src = os.path.join(tmp, "r.md")
            with open(src, "w", encoding="utf-8") as f:
                f.write(REPORT)
            r = self.run_cli(SCRIPTS, src)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("inside the git working tree", r.stderr)


if __name__ == "__main__":
    unittest.main()
