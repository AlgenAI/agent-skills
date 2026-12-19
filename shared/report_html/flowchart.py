"""Draw a simple Mermaid flowchart as static SVG, so the page needs no script.

Covers what a data-flow diagram in a report uses: `flowchart`/`graph` with LR, RL, TD, TB or BT;
nodes with rectangle, rounded, stadium, database, circle and decision shapes; solid, dotted and
thick links, with or without a label; chains (`a --> b --> c`). Subgraphs are flattened; style,
class and click lines are ignored. Anything else returns None, and the page shows the source.
"""

from __future__ import annotations

import html
import re

NODE_ID = re.compile(r"\s*([A-Za-z0-9_][\w.-]*)")
SHAPES = [  # (opening, closing, shape), longest openings first
    ("[(", ")]", "db"), ("((", "))", "circle"), ("([", "])", "round"), ("[[", "]]", "rect"),
    ("[/", "/]", "rect"), ("[\\", "\\]", "rect"), ("{{", "}}", "diamond"), ("[", "]", "rect"),
    ("(", ")", "round"), ("{", "}", "diamond"), (">", "]", "rect"),
]
LINKS = [  # regex at the current position -> (style, label group or None)
    (re.compile(r"\s*(-{2,}>|-\.+->|={2,}>|-{3,}|-\.+-|={3,})(?:\s*\|([^|]*)\|)?"), None),
    (re.compile(r"\s*--\s+(.+?)\s+(-{2,}>|-{3,})"), "dash-label"),
    (re.compile(r"\s*-\.\s+(.+?)\s+\.+->"), "dot-label"),
    (re.compile(r"\s*==\s+(.+?)\s+={2,}>"), "thick-label"),
]
IGNORED = re.compile(r"^\s*(%%|classDef\b|class\b|style\b|linkStyle\b|click\b|direction\b|end\s*$|"
                     r"subgraph\b)")
CHAR_W, LINE_H, PAD_X, PAD_Y, GAP_RANK, GAP_NODE = 7.0, 17, 14, 10, 64, 22


def _label(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        raw = raw[1:-1]
    return re.sub(r"<br\s*/?>", "\n", raw, flags=re.I).strip()


def _node(line: str, pos: int, nodes: dict, order: list) -> int | None:
    m = NODE_ID.match(line, pos)
    if not m:
        return None
    nid, pos = m.group(1), m.end()
    for opening, closing, shape in SHAPES:
        if line.startswith(opening, pos):
            end = line.find(closing, pos + len(opening))
            if end < 0:
                return None
            text = _label(line[pos + len(opening):end])
            nodes[nid] = {"label": text or nid, "shape": shape}
            pos = end + len(closing)
            break
    else:
        nodes.setdefault(nid, {"label": nid, "shape": "rect"})
    if nid not in order:
        order.append(nid)
    return pos


def _link(line: str, pos: int) -> tuple[int, str, str] | None:
    for rx, kind in LINKS:
        m = rx.match(line, pos)
        if not m:
            continue
        if kind is None:
            op, label = m.group(1), m.group(2) or ""
        else:
            op, label = {"dash-label": "-->", "dot-label": "-.->", "thick-label": "==>"}[kind], m.group(1)
            if kind == "dash-label" and m.group(2).startswith("---"):
                op = "---"
        style = "dot" if "." in op else "thick" if "=" in op else "solid"
        arrow = op.endswith(">")
        return m.end(), f"{style}{'>' if arrow else ''}", _label(label)
    return None


def parse(src: str) -> tuple[str, dict, list, list] | None:
    lines = [ln for ln in src.replace("\r", "").split("\n") if ln.strip()]
    if not lines:
        return None
    head = re.match(r"^\s*(flowchart|graph)\s+(LR|RL|TD|TB|BT)\s*;?\s*$", lines[0], re.I)
    if not head:
        return None
    direction = head.group(2).upper()
    nodes: dict = {}
    order: list = []
    edges: list = []
    for line in lines[1:]:
        if IGNORED.match(line):
            continue
        for stmt in (s for s in line.split(";") if s.strip()):
            pos = _node(stmt, 0, nodes, order)
            if pos is None:
                return None
            prev = order[order.index(NODE_ID.match(stmt).group(1))]
            while stmt[pos:].strip():
                link = _link(stmt, pos)
                if link is None:
                    return None
                pos, style, label = link
                start = pos
                pos = _node(stmt, pos, nodes, order)
                if pos is None:
                    return None
                nxt = NODE_ID.match(stmt, start).group(1)
                edges.append((prev, nxt, style, label))
                prev = nxt
    if not order or len(order) > 60:
        return None
    return direction, nodes, order, edges


def _ranks(order: list, edges: list) -> dict:
    succ: dict = {n: [] for n in order}
    for a, b, _, _ in edges:
        if a != b:
            succ[a].append(b)
    back, state = set(), {}

    def visit(n: str) -> None:
        stack = [(n, iter(succ[n]))]
        state[n] = 1
        while stack:
            node, it = stack[-1]
            for m in it:
                if state.get(m) == 1:
                    back.add((node, m))
                elif m not in state:
                    state[m] = 1
                    stack.append((m, iter(succ[m])))
                    break
            else:
                state[node] = 2
                stack.pop()

    for n in order:
        if n not in state:
            visit(n)
    rank = {n: 0 for n in order}
    for _ in range(len(order)):
        changed = False
        for a, b, _, _ in edges:
            if a != b and (a, b) not in back and rank[b] < rank[a] + 1:
                rank[b] = rank[a] + 1
                changed = True
        if not changed:
            break
    # Pull each source next to the first node it feeds, so its edge does not cross a column.
    for n in order:
        targets = [rank[b] for a, b, _, _ in edges if a == n and b != n and (a, b) not in back]
        if targets and not any(b == n for _, b, _, _ in edges):
            rank[n] = max(rank[n], min(targets) - 1)
    return rank, back


def _text(x: float, y: float, lines: list[str], size: int = 13, weight: str = "500") -> str:
    top = y - (len(lines) - 1) * LINE_H / 2
    spans = "".join(f'<tspan x="{x:.1f}" y="{top + i * LINE_H + 4.5:.1f}">{html.escape(t)}</tspan>'
                    for i, t in enumerate(lines))
    return (f'<text text-anchor="middle" font-size="{size}" font-weight="{weight}" '
            f'fill="#1C1A16">{spans}</text>')


def _clip(cx: float, cy: float, w: float, h: float, tx: float, ty: float) -> tuple[float, float]:
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    scale = min((w / 2) / abs(dx) if dx else float("inf"), (h / 2) / abs(dy) if dy else float("inf"))
    return cx + dx * scale, cy + dy * scale


def to_svg(src: str) -> str | None:
    parsed = parse(src)
    if parsed is None:
        return None
    direction, nodes, order, edges = parsed
    rank, back = _ranks(order, edges)
    horizontal = direction in ("LR", "RL")

    # Box sizes as (along the rank axis, across it): x and y for LR, y and x for TD.
    box: dict = {}
    for n in order:
        lines = nodes[n]["label"].split("\n")
        w = max(90.0, max(len(t) for t in lines) * CHAR_W + 2 * PAD_X)
        h = len(lines) * LINE_H + 2 * PAD_Y + (10 if nodes[n]["shape"] == "db" else 0)
        if nodes[n]["shape"] == "diamond":
            w, h = w * 1.3, h * 1.5
        box[n] = (w, h, lines) if horizontal else (h, w, lines)

    # Edges that skip columns pass through a placeholder in each column they cross, so they
    # run in the gaps between boxes instead of through them.
    layers: dict = {}
    for n in order:
        layers.setdefault(rank[n], []).append(n)
    chains = []
    for e, (a, b, style, label) in enumerate(edges):
        if a == b or (a, b) in back or rank[b] <= rank[a]:
            chains.append(None)
            continue
        dummies = [("~", e, r) for r in range(rank[a] + 1, rank[b])]
        for d in dummies:
            layers.setdefault(d[2], []).append(d)
            box[d] = (0.0, 6.0, [])
        chains.append([a] + dummies + [b])
    links_up: dict = {}
    links_down: dict = {}
    for ch in chains:
        for u, v in zip(ch or [], (ch or [])[1:]):
            links_down.setdefault(u, []).append(v)
            links_up.setdefault(v, []).append(u)

    # Order within each column: barycentre of neighbours, down, up, down.
    slot = {n: i for r in layers for i, n in enumerate(layers[r])}
    ranks_sorted = sorted(layers)
    for sweep, nbrs in ((ranks_sorted[1:], links_up), (ranks_sorted[-2::-1], links_down),
                        (ranks_sorted[1:], links_up)):
        for r in sweep:
            def key(n, nbrs=nbrs):
                ps = [slot[p] for p in nbrs.get(n, []) if p in slot]
                return (sum(ps) / len(ps)) if ps else slot[n]
            layers[r].sort(key=key)
            for i, n in enumerate(layers[r]):
                slot[n] = i

    # Gap after each column: room for the widest label on edges leaving it.
    label_w = {}
    for ch, (_, _, _, label) in zip(chains, edges):
        if ch and label:
            lines_ = label.split("\n")
            width = (max(len(t) for t in lines_) * 6.4 + 12 if horizontal
                     else len(lines_) * LINE_H + 4) + 40
            r0 = rank[ch[0]]
            label_w[r0] = max(label_w.get(r0, 0), width)
    extent = {r: max(box[n][0] for n in ns) for r, ns in layers.items()}
    cross_total = {r: sum(box[n][1] for n in ns) + GAP_NODE * (len(ns) - 1)
                   for r, ns in layers.items()}
    span = max(cross_total.values())
    col: dict = {}
    pos: dict = {}
    along = 20.0
    for r in ranks_sorted:
        col[r] = (along, along + extent[r])
        cross = 20 + (span - cross_total[r]) / 2
        for n in layers[r]:
            pos[n] = (along + extent[r] / 2, cross + box[n][1] / 2)
            cross += box[n][1] + GAP_NODE
        along += extent[r] + max(GAP_RANK, label_w.get(r, 0))
    size_along = along - max(GAP_RANK, label_w.get(ranks_sorted[-1], 0)) + 20
    size_cross = span + 40
    flip = direction in ("RL", "BT")

    def xy(a: float, c: float) -> tuple[float, float]:
        if flip:
            a = size_along - a
        return (a, c) if horizontal else (c, a)

    def pt(a: float, c: float) -> str:
        x, y = xy(a, c)
        return f"{x:.1f},{y:.1f}"

    out_edges, out_labels, placed = [], [], []
    for ch, (a, b, style, label) in zip(chains, edges):
        colour = "#7A7468" if style.startswith("dot") else "#4A453C"
        dash = ' stroke-dasharray="5 4"' if style.startswith("dot") else ""
        weight = 2.4 if style.startswith("thick") else 1.4
        if ch is None:  # back edge or same column: a straight line between box edges
            (aa, ac), (ba, bc) = pos[a], pos[b]
            ax_, ay_ = xy(aa, ac)
            bx_, by_ = xy(ba, bc)
            wa, ha = (box[a][0], box[a][1]) if horizontal else (box[a][1], box[a][0])
            wb, hb = (box[b][0], box[b][1]) if horizontal else (box[b][1], box[b][0])
            x1, y1 = _clip(ax_, ay_, wa, ha, bx_, by_)
            x2, y2 = _clip(bx_, by_, wb, hb, ax_, ay_)
            out_edges.append(f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" fill="none" '
                             f'stroke="{colour}" stroke-width="{weight}"{dash}/>')
            end, before = (x2, y2), (x1, y1)
            mid = ((x1 + x2) / 2, (y1 + y2) / 2)
        else:
            # Leave the box straight out to the column edge, curve across each gap, run
            # straight through skipped columns, and enter the target straight.
            n0 = ch[0]
            a0, c0 = pos[n0]
            d = f"M{pt(a0 + box[n0][0] / 2, c0)} L{pt(col[rank[n0]][1], c0)}"
            prev_a, prev_c = col[rank[n0]][1], c0
            mid = None
            lab_along = 0.0
            if label:
                lab_lines = label.split("\n")
                lab_along = (max(len(t) for t in lab_lines) * 6.4 + 12 if horizontal
                             else len(lab_lines) * LINE_H + 4)
            for v in ch[1:]:
                r = rank[v] if v in rank else v[2]
                va, vc = col[r][0], pos[v][1]
                m = (prev_a + va) / 2
                d += f" C{pt(m, prev_c)} {pt(m, vc)} {pt(va, vc)}"
                if mid is None:  # on the flat end of the first hop, clear of the fan-out
                    mid = xy(va - lab_along / 2 - 8, vc)
                if isinstance(v, tuple):
                    d += f" L{pt(col[r][1], vc)}"
                    prev_a, prev_c = col[r][1], vc
                else:
                    end_a = pos[v][0] - box[v][0] / 2
                    d += f" L{pt(end_a - 1, vc)}"
                    end, before = xy(end_a, vc), xy(end_a - 10, vc)
            out_edges.append(f'<path d="{d}" fill="none" stroke="{colour}" '
                             f'stroke-width="{weight}"{dash}/>')
        if style.endswith(">"):
            (x2, y2), (x1, y1) = end, before
            length = max(1e-6, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
            ux, uy = (x2 - x1) / length, (y2 - y1) / length
            bx_, by_ = x2 - ux * 9, y2 - uy * 9
            pts = [(x2, y2), (bx_ - uy * 4.5, by_ + ux * 4.5), (bx_ + uy * 4.5, by_ - ux * 4.5)]
            out_edges.append('<polygon points="' + " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
                             + f'" fill="{colour}"/>')
        if label:
            lines = label.split("\n")
            lw = max(len(t) for t in lines) * 6.4 + 12
            lh = len(lines) * LINE_H + 4
            mx, my = mid
            for _ in range(8):  # step clear of labels already placed
                rect = (mx - lw / 2, my - lh / 2, mx + lw / 2, my + lh / 2)
                if not any(rect[0] < q[2] and q[0] < rect[2] and rect[1] < q[3] and q[1] < rect[3]
                           for q in placed):
                    break
                my += lh + 2
            placed.append((mx - lw / 2, my - lh / 2, mx + lw / 2, my + lh / 2))
            out_labels.append(f'<rect x="{mx - lw / 2:.1f}" y="{my - lh / 2:.1f}" width="{lw:.1f}" '
                              f'height="{lh:.1f}" rx="4" fill="#FBF9F5" stroke="#E4DED2"/>')
            out_labels.append(_text(mx, my, lines, 11.5, "400").replace('fill="#1C1A16"',
                                                                          'fill="#5E584D"'))

    out_nodes = []
    for n in order:
        a, c = pos[n]
        cx, cy = xy(a, c)
        w, h = (box[n][0], box[n][1]) if horizontal else (box[n][1], box[n][0])
        lines = box[n][2]
        x, y, shape = cx - w / 2, cy - h / 2, nodes[n]["shape"]
        stroke = 'stroke="#B8860B" stroke-width="1.4"'
        if shape == "db":
            e = 7
            out_nodes.append(f'<path d="M{x:.1f},{y + e:.1f} a{w / 2:.1f},{e} 0 0 0 {w:.1f},0 '
                             f'v{h - 2 * e:.1f} a{w / 2:.1f},{e} 0 0 1 {-w:.1f},0 Z" '
                             f'fill="#FBF3DC" {stroke}/>')
            out_nodes.append(f'<path d="M{x:.1f},{y + e:.1f} a{w / 2:.1f},{e} 0 0 1 {w:.1f},0 '
                             f'a{w / 2:.1f},{e} 0 0 1 {-w:.1f},0" fill="#FBF3DC" {stroke}/>')
            cy += e / 2
        elif shape == "diamond":
            pts = f"{cx:.1f},{y:.1f} {x + w:.1f},{cy:.1f} {cx:.1f},{y + h:.1f} {x:.1f},{cy:.1f}"
            out_nodes.append(f'<polygon points="{pts}" fill="#FFFFFF" {stroke}/>')
        else:
            rx = h / 2 if shape in ("round", "circle") else 6
            out_nodes.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                             f'rx="{rx:.1f}" fill="#FFFFFF" {stroke}/>')
        out_nodes.append(_text(cx, cy, lines))

    width, height = (size_along, size_cross) if horizontal else (size_cross, size_along)
    body = "".join(out_edges + out_nodes + out_labels)  # labels last, so no box covers them
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
            f'width="{width:.0f}" height="{height:.0f}" role="img" '
            f'aria-label="Data-flow diagram" font-family="-apple-system,Segoe UI,Roboto,Arial,'
            f'sans-serif">{body}</svg>')
