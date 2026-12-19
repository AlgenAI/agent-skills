"""Markdown report to one self-contained HTML page. See the package docstring for the rules."""

from __future__ import annotations

import html
import os
import re

from .flowchart import to_svg

HERE = os.path.dirname(os.path.abspath(__file__))
SEVERITIES = ("critical", "high", "medium", "low")
MAX_INPUT = 5 * 1024 * 1024

# Lines that speak to the person in the conversation, not to a reader of the page.
CHAT_ONLY = re.compile(r"^\*\*Which work packages should I implement\?\*\*", re.I)

ITEM = re.compile(r"^(\s*)([-*+]|\d{1,3}[.)])\s+(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w+-]*)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SEV_HEADING = re.compile(r"^\[(critical|high|medium|low)\b([^\]]*)\]\s*(.*)$", re.I)
# "### Medium findings", "### Low findings", "### Medium and Low findings": a table of findings.
SEV_TABLE_HEADING = re.compile(r"^(critical|high|medium|low)(\s+and\s+(critical|high|medium|low))?"
                               r"\s+findings\b", re.I)
FINDING_ID = re.compile(r"^[A-Z][\w.]*\d[\w.-]*$")
FIELD = re.compile(r"^(?:\*\*)?([A-Z][\w /()'-]{0,28}?)(?:\*\*)?:(?:\*\*)?(?:\s+(.*))?$")
HR = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
TITLE_DATE = re.compile(r",?\s*\(?(\d{4}-\d{2}-\d{2})\)?\s*$")
META_LINE = re.compile(r"^[^:·|]{1,30}:\s*[^·]+(\s+·\s+[^:·]{1,30}:\s*[^·]+)+$")
LOCATION = re.compile(r"^[\w.@~+-]*(/[\w.@~+-]+)*\.?[\w-]*:\d+([-–]\d+)?$|^[\w.@~+-]+(/[\w.@~+-]+)+/?$|"
                      r"^aws:")
STATUSES = [  # (pattern at the start of a status, css class)
    (r"no longer applicable|not applicable", "na"), (r"still open|open", "open"),
    (r"fixed", "fixed"), (r"new", "new"), (r"worsened", "worse"),
    (r"re-?rated|changed|narrowed|corrected|widened", "changed"),
]
STATUS_RX = re.compile(r"^\s*(" + "|".join(p for p, _ in STATUSES) + r")\b[\s:;,.-]*(.*)$", re.I)


def _status_class(word: str) -> str:
    for pattern, css in STATUSES:
        if re.fullmatch(pattern, word, re.I):
            return css
    return "changed"


class Page:
    """State for one render: finding anchors, notes for the person running it."""

    def __init__(self) -> None:
        self.anchors: dict[str, str] = {}
        self.first: dict[str, str] = {}
        self.counts: dict[str, int] = {s: 0 for s in SEVERITIES}
        self.notes: list[str] = []
        self.id_rx: re.Pattern | None = None
        self.slugs: dict[str, int] = {}

    # ------------------------------------------------------------ inline

    def inline(self, text: str, link_ids: bool = True) -> str:
        """Escape text, then apply code spans, links, finding IDs, bold and italic."""
        held: list[str] = []

        def hold(fragment: str) -> str:
            held.append(fragment)
            return f"\x00{len(held) - 1}\x00"

        text = text.replace("\x00", "")
        parts = re.split(r"(`+)(.+?)\1", text)
        out = []
        for i in range(0, len(parts), 3):
            out.append(html.escape(parts[i], quote=True))
            if i + 2 < len(parts):
                out.append(hold(_code(parts[i + 2].strip())))
        s = "".join(out)

        def link(m: re.Match) -> str:
            label, href = _emphasis(m.group(1)), _safe_href(m.group(2))
            if href is None:
                return hold(label)
            return hold(f'<a href="{href}" rel="noopener noreferrer">{label}</a>')

        s = re.sub(r"\[([^\]\x00]+)\]\(([^)\s\x00]+)\)", link, s)
        if link_ids and self.id_rx is not None:
            s = self.id_rx.sub(lambda m: hold(f'<a class="idref" href="#{self.anchors[m.group(1)]}">'
                                              f"{m.group(1)}</a>"), s)
        # A masked value (account ****3874, card ****1111) is text, not an emphasis marker.
        s = re.sub(r"(?<![\w*])\*{3,}(?=[0-9A-Za-z])", lambda m: hold(m.group(0)), s)
        s = _emphasis(s)
        for _ in range(3):  # held fragments may hold others
            s = re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], s)
        return s

    def cell(self, text: str, status_col: bool = False) -> str:
        word = text.strip().strip("*").lower()
        if word in SEVERITIES:
            return _sev_badge(word)
        status = STATUS_RX.match(text.strip().strip("*")) if status_col else None
        if status:
            rest = status.group(2)
            return _status_badge(status.group(1)) + (f" {self.inline(rest)}" if rest else "")
        return self.inline(text.strip())

    def slug(self, text: str, prefix: str = "") -> str:
        base = prefix + (re.sub(r"[^a-z0-9]+", "-", re.sub(r"`|\*", "", text).lower()).strip("-")
                         or "section")
        self.slugs[base] = self.slugs.get(base, 0) + 1
        return base if self.slugs[base] == 1 else f"{base}-{self.slugs[base]}"


# ---------------------------------------------------------------- inline helpers


def _safe_href(url: str) -> str | None:
    raw = html.unescape(url).strip()
    if raw.startswith("#") or re.match(r"^(https?:|mailto:)", raw, re.I):
        return html.escape(raw, quote=True)
    return None


def _emphasis(s: str) -> str:
    s = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", s)


def _code(raw: str) -> str:
    """A code span. Paths and path:line get their own style and break only after / and :."""
    body = html.escape(raw, quote=True)
    if LOCATION.match(raw) and " " not in raw:
        body = re.sub(r"([/:])", r"\1<wbr>", body)
        return f'<code class="loc">{body}</code>'
    return f"<code>{body}</code>"


def _sev_badge(sev: str) -> str:
    return f'<span class="sev sev-{sev}">{sev.capitalize()}</span>'


def _status_badge(word: str) -> str:
    return f'<span class="status st-{_status_class(word)}">{html.escape(word.lower())}</span>'


# ---------------------------------------------------------------- blocks


def _split_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells = re.split(r"(?<!\\)\|", line)
    return [c.replace("\\|", "|").strip() for c in cells]


def _starts_block(lines: list[str], i: int) -> bool:
    line = lines[i]
    return bool(HEADING.match(line) or FENCE.match(line) or ITEM.match(line)
                or line.lstrip().startswith(">") or HR.match(line)
                or (line.lstrip().startswith("|") and i + 1 < len(lines)
                    and TABLE_SEP.match(lines[i + 1])))


def _list_tree(entries: list[tuple[int, str, str]]) -> list[dict]:
    root: list[dict] = []
    stack: list[tuple[int, list[dict]]] = [(-1, root)]
    for indent, marker, text in entries:
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        item = {"text": text, "ordered": marker[0].isdigit(), "children": []}
        stack[-1][1].append(item)
        stack.append((indent, item["children"]))
    return root


def parse(text: str) -> list[tuple]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks: list[tuple] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        fence = FENCE.match(line)
        if fence:
            mark, lang = fence.group(1), fence.group(2).lower()
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(mark):
                body.append(lines[i])
                i += 1
            blocks.append(("code", lang, "\n".join(body)))
            i += 1
            continue
        head = HEADING.match(line)
        if head:
            blocks.append(("h", len(head.group(1)), head.group(2)))
            i += 1
            continue
        if HR.match(line):
            blocks.append(("hr",))
            i += 1
            continue
        if line.lstrip().startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quoted.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append(("quote", parse("\n".join(quoted))))
            continue
        if line.lstrip().startswith("|") and i + 1 < len(lines) and TABLE_SEP.match(lines[i + 1]):
            header = _split_row(line)
            aligns = []
            for c in _split_row(lines[i + 1]):
                aligns.append("right" if c.endswith(":") and not c.startswith(":")
                              else "center" if c.startswith(":") and c.endswith(":") else "")
            rows = []
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(_split_row(lines[i]))
                i += 1
            blocks.append(("table", header, aligns, rows))
            continue
        if ITEM.match(line):
            entries: list[tuple[int, str, str]] = []
            while i < len(lines):
                cur = lines[i]
                m = ITEM.match(cur)
                if m:
                    entries.append((len(m.group(1).expandtabs(4)), m.group(2), m.group(3)))
                elif cur.strip() and cur[:1] in (" ", "\t") and entries:
                    ind, mk, txt = entries[-1]
                    entries[-1] = (ind, mk, f"{txt} {cur.strip()}")
                elif not cur.strip() and i + 1 < len(lines) and ITEM.match(lines[i + 1]):
                    pass  # a blank line between items keeps the list going
                else:
                    break
                i += 1
            blocks.append(("list", _list_tree(entries)))
            continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not _starts_block(lines, i):
            para.append(lines[i].strip())
            i += 1
        text_ = " ".join(para)
        if not CHAT_ONLY.match(text_):
            blocks.append(("p", text_))
    return blocks


# ---------------------------------------------------------------- findings


def _col(header: list[str], *names: str) -> int | None:
    for n, h in enumerate(header):
        if re.sub(r"[^a-z ]", "", h.lower()).strip().split(" ")[0] in names:
            return n
    return None


def _label(header: str) -> str:
    """A column header as a field label: "Root cause (`path:line`)" reads as "Root cause"."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", header).strip() or header


def _cards_from_table(sev_default: str, table: tuple) -> list[dict] | None:
    """Rows of a Medium/Low findings table, one compact card each; None if it has no ID column."""
    header, _, rows = table[1], table[2], table[3]
    id_col = _col(header, "id")
    if id_col is None:
        return None
    sev_col = _col(header, "severity")
    status_col = _col(header, "status")
    title_col = _col(header, "ticket", "title", "finding", "summary")
    cards = []
    for r in rows:
        r = r + [""] * (len(header) - len(r))
        sev = r[sev_col].strip().strip("*").lower() if sev_col is not None else sev_default
        if sev not in SEVERITIES:
            sev = sev_default
        fields = [(_label(header[n]), r[n]) for n in range(len(header))
                  if n not in (id_col, sev_col, status_col, title_col) and r[n].strip()]
        status = STATUS_RX.match(r[status_col]) if status_col is not None else None
        cards.append({"sev": sev, "cond": "", "id": r[id_col].strip().strip("`"),
                      "title": r[title_col] if title_col is not None else "",
                      "status": (status.group(1), status.group(2)) if status else None,
                      "fields": fields, "children": {}, "body": [], "compact": True})
    return cards


def _card_from_heading(heading: str, body: list[tuple]) -> dict:
    m = SEV_HEADING.match(heading)
    sev = m.group(1).lower()
    cond = m.group(2).strip().lstrip(";,").strip()
    rest = m.group(3).strip()
    ident, _, title = rest.partition(" ")
    if not FINDING_ID.match(ident.strip("`")):
        ident, title = "", rest
    card = {"sev": sev, "cond": cond, "id": ident.strip("`"), "title": title, "status": None,
            "fields": [], "children": {}, "body": list(body), "compact": False}
    if card["body"] and card["body"][0][0] == "list":
        items = card["body"][0][1]
        matched = [FIELD.match(it["text"]) for it in items]
        if items and all(matched):
            card["body"].pop(0)
            for it, fm in zip(items, matched):
                label, value = fm.group(1).strip(), fm.group(2) or ""
                if label.lower() == "status":
                    st = STATUS_RX.match(value)
                    card["status"] = (st.group(1), st.group(2)) if st else (value, "")
                    continue
                card["fields"].append((label, value))
                if it["children"]:
                    card["children"][len(card["fields"]) - 1] = it["children"]
    return card


def _collect(blocks: list[tuple], in_findings: bool) -> list:
    """Blocks of one section, with finding headings and Medium/Low tables turned into cards."""
    out: list = []
    i = 0
    while i < len(blocks):
        b = blocks[i]
        if b[0] == "h" and b[1] == 3:
            j = i + 1
            while j < len(blocks) and not (blocks[j][0] == "h" and blocks[j][1] <= 3):
                j += 1
            body = blocks[i + 1:j]
            m = SEV_HEADING.match(b[2])
            t = SEV_TABLE_HEADING.match(b[2])
            tables = [x for x in body if x[0] == "table"]
            if (in_findings and (t or (m and not FINDING_ID.match(m.group(3).split(" ")[0].strip("`"))))
                    and len(tables) == 1):
                sev = (t.group(1) if t else m.group(1)).lower()
                cards = _cards_from_table(sev, tables[0])
                if cards is not None:
                    out.append(("h", 3, b[2] if t else m.group(3)))
                    out.extend(x for x in body if x[0] != "table")
                    out.extend(("card", c) for c in cards)
                    i = j
                    continue
            if m:
                out.append(("card", _card_from_heading(b[2], body)))
                i = j
                continue
        out.append(b)
        i += 1
    return out


# ---------------------------------------------------------------- html


def _list_html(page: Page, items: list[dict]) -> str:
    tag = "ol" if items and items[0]["ordered"] else "ul"
    out = [f"<{tag}>"]
    for it in items:
        kids = _list_html(page, it["children"]) if it["children"] else ""
        out.append(f"<li>{page.inline(it['text'])}{kids}</li>")
    out.append(f"</{tag}>")
    return "".join(out)


def _table_html(page: Page, header: list[str], aligns: list[str], rows: list[list[str]]) -> str:
    status = {n for n, h in enumerate(header) if h.strip().strip("*").lower() == "status"}

    def tr(tag: str, cells: list[str]) -> str:
        out = []
        for n, c in enumerate(cells):
            al = aligns[n] if n < len(aligns) else ""
            style = f' class="a-{al}"' if al else ""
            text = page.cell(c, n in status) if tag == "td" else page.inline(c, False)
            out.append(f"<{tag}{style}>{text}</{tag}>")
        return "<tr>" + "".join(out) + "</tr>"

    body = "".join(tr("td", r + [""] * (len(header) - len(r))) for r in rows)
    return (f'<div class="table"><table><thead>{tr("th", header)}</thead>'
            f"<tbody>{body}</tbody></table></div>")


def _tiles(page: Page, rows: list[list[str]]) -> str:
    tiles = []
    for r in rows:
        if len(r) >= 2 and r[0].strip().strip("*").lower() in SEVERITIES:
            sev = r[0].strip().strip("*").lower()
            m = re.match(r"^\s*(\d+)\s*(.*)$", r[1])
            count, note = (m.group(1), m.group(2).strip()) if m else (r[1].strip() or "0", "")
            if m and page.first and int(count) != page.counts[sev]:
                page.notes.append(f"the summary gives {count} {sev} finding(s); the report has "
                                  f"{page.counts[sev]} {sev} finding card(s) or table rows")
            note_html = f'<span class="note">{page.inline(note)}</span>' if note else ""
            inner = (f'<span class="n">{html.escape(count)}</span>'
                     f'<span class="l">{sev.capitalize()}</span>{note_html}')
            if sev in page.first:
                tiles.append(f'<a class="tile tile-{sev}" href="#{page.first[sev]}">{inner}</a>')
            else:
                tiles.append(f'<div class="tile tile-{sev}">{inner}</div>')
    return f'<div class="tiles">{"".join(tiles)}</div>' if tiles else ""


def _card_html(page: Page, c: dict, section: str) -> str:
    anchor = c["anchor"]
    cond = f'<span class="cond">{page.inline(c["cond"], False)}</span>' if c["cond"] else ""
    ident = f'<a class="fid" href="#{anchor}">{html.escape(c["id"])}</a>' if c["id"] else ""
    status = ""
    if c["status"]:
        word, detail = c["status"]
        status = _status_badge(word) + (f'<span class="stnote">{page.inline(detail)}</span>'
                                        if detail else "")
    title = f'<h3>{page.inline(c["title"], False)}</h3>' if c["title"].strip() else ""
    fields = ""
    if c["fields"]:
        rows = []
        for n, (label, value) in enumerate(c["fields"]):
            kids = c["children"].get(n)
            rows.append(f"<dt>{page.inline(label, False)}</dt><dd>{page.inline(value)}"
                        f"{_list_html(page, kids) if kids else ''}</dd>")
        fields = f'<dl>{"".join(rows)}</dl>'
        if c["compact"]:
            fields = '<div class="kvs">' + "".join(
                f'<span class="kv"><b>{page.inline(label, False)}</b> {page.inline(value)}</span>'
                for label, value in c["fields"]) + "</div>"
    body = "".join(_block_html(page, x, section) for x in c["body"])
    kind = " compact" if c["compact"] else ""
    return (f'<article class="finding f-{c["sev"]}{kind}" id="{anchor}"><header>'
            f'{_sev_badge(c["sev"])}{status}{cond}{ident}{title}</header>'
            f'<div class="fbody">{fields}{body}</div></article>')


def _block_html(page: Page, b: tuple, section: str) -> str:
    kind = b[0]
    if kind == "card":
        return _card_html(page, b[1], section)
    if kind == "p":
        return f"<p>{page.inline(b[1])}</p>"
    if kind == "h":
        level = min(max(b[1], 3), 6)
        return f"<h{level}>{page.inline(b[2])}</h{level}>"
    if kind == "hr":
        return "<hr>"
    if kind == "list":
        return _list_html(page, b[1])
    if kind == "quote":
        return f'<blockquote>{"".join(_block_html(page, x, section) for x in b[1])}</blockquote>'
    if kind == "table":
        tiles = (_tiles(page, b[3]) if section.startswith("summary")
                 and b[1][0].strip().lower() == "severity" else "")
        return tiles + _table_html(page, b[1], b[2], b[3])
    if kind == "code":
        lang, body = b[1], html.escape(b[2], quote=True)
        if lang == "mermaid":
            svg = to_svg(b[2])
            if svg is None:
                page.notes.append("a Mermaid diagram uses syntax the page cannot draw; it is "
                                  "shown as source")
                return ('<figure class="diagram"><figcaption>Data-flow diagram (Mermaid source; '
                        "this page runs no script, so it cannot draw this one)</figcaption>"
                        f"<pre><code>{body}</code></pre></figure>")
            return (f'<figure class="diagram"><div class="svg">{svg}</div><figcaption>Data-flow '
                    "diagram. Dashed lines are assumed or not reached.</figcaption>"
                    f"<details><summary>Mermaid source</summary><pre><code>{body}</code></pre>"
                    "</details></figure>")
        return f"<pre><code>{body}</code></pre>"
    return ""


def render_with_notes(markdown: str, skill: str = "", version: str = "") -> tuple[str, list[str]]:
    page = Page()
    blocks = parse(markdown)
    title = "Compliance review"
    if blocks and blocks[0][0] == "h" and blocks[0][1] == 1:
        title = blocks.pop(0)[2]
    meta: list[tuple[str, str]] = []
    if blocks and blocks[0][0] == "p" and META_LINE.match(blocks[0][1]):
        for part in blocks.pop(0)[1].split(" · "):
            key, _, value = part.partition(":")
            meta.append((key.strip().strip("*"), value.strip()))
    notice = []
    if blocks and blocks[0][0] == "quote":
        notice = blocks.pop(0)[1]
    eyebrow, sep, subject = title.partition(": ")
    if not sep:
        eyebrow, subject = "", title
    date = TITLE_DATE.search(subject)
    if date and subject[:date.start()].strip():
        subject = subject[:date.start()].strip()
        if not any(k.lower() == "date" for k, _ in meta):
            meta.append(("Date", date.group(1)))

    sections: list[list] = []
    lead: list[tuple] = []
    for b in blocks:
        if b[0] == "h" and b[1] <= 2:
            sections.append([b[2], []])
        elif sections:
            sections[-1][1].append(b)
        else:
            lead.append(b)
    keyed = [(h, re.sub(r"[^a-z]+", " ", h.lower()).strip(), body) for h, body in sections]
    collected = [(h, key, _collect(body, key.startswith("findings"))) for h, key, body in keyed]
    lead = _collect(lead, False)

    # Anchors for every finding, first finding per severity, counts, and duplicate IDs.
    for _, _, items in [("", "", lead)] + collected:
        for it in items:
            if it[0] != "card":
                continue
            c = it[1]
            base = f"f-{c['id']}" if c["id"] else f"f-{c['sev']}"
            c["anchor"] = page.slug(base)
            if c["id"]:
                if c["id"] in page.anchors:
                    page.notes.append(f"finding ID {c['id']} is used more than once; give each "
                                      "finding its own ID (for example C2-1, C2-2)")
                else:
                    page.anchors[c["id"]] = c["anchor"]
            page.first.setdefault(c["sev"], c["anchor"])
            page.counts[c["sev"]] += 1
    if page.anchors:
        ids = sorted(page.anchors, key=len, reverse=True)
        page.id_rx = re.compile(r"(?<![\w-])(" + "|".join(re.escape(i) for i in ids) + r")(?![\w-])")

    nav = []
    body_html = "".join(_block_html(page, b, "") for b in lead)
    for h, key, items in collected:
        sid = page.slug(h)
        sub = ""
        if key.startswith("findings") and any(page.counts.values()):
            sub = "".join(f'<a class="sub" href="#{page.first[s]}">{s.capitalize()} '
                          f"<b>{page.counts[s]}</b></a>" for s in SEVERITIES if s in page.first)
        nav.append(f'<a href="#{sid}">{page.inline(h, False)}</a>{sub}')
        inner = "".join(_block_html(page, b, key) for b in items)
        body_html += f'<section id="{sid}"><h2>{page.inline(h, False)}</h2>{inner}</section>'

    made_by = " ".join(x for x in (skill, version) if x)
    made_by = f" by {html.escape(made_by)}" if made_by else ""
    with open(os.path.join(HERE, "logo.svg"), encoding="utf-8") as f:
        logo = f.read().strip()
    with open(os.path.join(HERE, "style.css"), encoding="utf-8") as f:
        css = f.read()
    plain_title = html.escape(re.sub(r"[`*]", "", title), quote=True)
    meta_html = "".join(f'<span><b>{page.inline(k, False)}</b> {page.inline(v, False)}</span>'
                        for k, v in meta)
    notice_html = "".join(_block_html(page, x, "") for x in notice)
    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'">
<meta name="referrer" content="no-referrer">
<title>{plain_title}</title>
<style>{css}</style>
</head>
<body>
<header class="band"><div class="wrap">
<div class="logo">{logo}</div>
{f'<div class="eyebrow">{page.inline(eyebrow, False)}</div>' if eyebrow else ''}
<h1>{page.inline(subject, False)}</h1>
{f'<div class="meta">{meta_html}</div>' if meta_html else ''}
</div></header>
<main class="wrap">
{f'<aside class="notice">{notice_html}</aside>' if notice_html else ''}
{f'<nav class="toc">{"".join(nav)}</nav>' if nav else ''}
{body_html}
</main>
<footer><div class="wrap">Rendered from the Markdown report{made_by}, Algen AI. An engineering review, not legal advice. The Markdown report is the record; this page adds nothing to it.</div></footer>
</body>
</html>
"""
    return page_html, page.notes


def render(markdown: str, skill: str = "", version: str = "") -> str:
    return render_with_notes(markdown, skill, version)[0]


def render_file(src: str, dst: str, skill: str = "", version: str = "") -> list[str]:
    """Render src into dst; returns notes for the person running it (mismatches, duplicates)."""
    if os.path.getsize(src) > MAX_INPUT:
        raise ValueError(f"{src} is larger than {MAX_INPUT // (1024 * 1024)} MB")
    with open(src, encoding="utf-8") as f:
        page, notes = render_with_notes(f.read(), skill, version)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    return notes
