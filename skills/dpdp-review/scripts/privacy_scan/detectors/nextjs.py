"""Next.js: App Router handlers (app/**/route.ts), Pages API routes (pages/api/**), Server
Actions ("use server"), and the middleware or proxy file that may guard them (C2)."""

from __future__ import annotations

import re

from ..files import JS_EXT
from .base import Detector

# Next.js: App Router handlers (app/**/route.ts), Pages API routes, and middleware or proxy.
NEXT_ROUTE_FILE = re.compile(r"(^|/)app/((?:[^/]+/)*)route\.(js|jsx|ts|tsx|mjs)$")
NEXT_PAGES_API = re.compile(r"(^|/)pages/(api/(?:[^/]+/)*[^/]+)\.(js|jsx|ts|tsx|mjs)$")
NEXT_EXPORT = re.compile(r"^\s*export\s+(?:async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE|HEAD|"
                         r"OPTIONS)\b|^\s*export\s+const\s+(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)"
                         r"\s*=|^\s*export\s*\{([^}]{1,300})\}")
NEXT_DEFAULT_EXPORT = re.compile(r"^\s*export\s+default\b")
NEXT_MIDDLEWARE_FILE = re.compile(r"(^|/)(middleware|proxy)\.(js|jsx|ts|tsx|mjs)$")
NEXT_MATCHER = re.compile(r"matcher\s*:\s*(\[[^\]]{0,400}\]|[\"'`][^\"'`]{0,200}[\"'`])")
NEXT_AUTH = re.compile(r"\bauth\s*\(\s*\)|getServerSession|getSession\s*\(|currentUser\s*\(|"
                       r"getToken\s*\(|require\w*(User|Auth|Session|Role|Admin)\w*\s*\(|withAuth|"
                       r"verify\w*\s*\(|jwtVerify|cookies\s*\(\s*\)\s*\.get\s*\(|"
                       r"\.cookies\.get\s*\(|headers\s*\(\s*\)\s*\.get\s*\(\s*[\"']authorization|"
                       r"get\s*\(\s*[\"']authorization|clerk|supabase\.auth|getUser\s*\(|"
                       r"validate\w*(Request|Session|Token)\s*\(|isAuthenticated|status\s*:\s*401|"
                       r"Unauthori[sz]ed", re.I)


def _next_js(rel: str, text: str, lines: list, r: dict) -> None:
    """Next.js App Router handlers, Pages API routes, and middleware or proxy files."""
    if not rel.endswith(JS_EXT):
        return
    authed = bool(NEXT_AUTH.search(text))
    rm, pm = NEXT_ROUTE_FILE.search(rel), NEXT_PAGES_API.search(rel)
    if rm or pm:
        parts = (rm.group(2) if rm else pm.group(2)).strip("/").split("/")
        parts = [x for x in parts if x and not (x.startswith("(") and x.endswith(")"))
                 and not x.startswith("@") and x != "index"]
        path = "/" + "/".join(parts)
        found = []
        for i, line in enumerate(lines, 1):
            em = NEXT_EXPORT.search(line)
            if rm and em:
                if em.group(3):
                    found += [(i, x) for x in re.findall(
                        r"\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b", em.group(3))]
                else:
                    found.append((i, em.group(1) or em.group(2)))
            elif pm and NEXT_DEFAULT_EXPORT.search(line):
                found.append((i, "ALL"))
        for i, method in found:
            label = f"{rel}:{i} {method} {path}"
            r["routes_total"] += 1
            r["routes"].append(label)
            if not authed:
                r["routes_no_auth"].append(label)
    elif NEXT_MIDDLEWARE_FILE.search(rel) and re.search(
            r"NextResponse|NextRequest|export\s+const\s+config|export\s+(default\s+)?"
            r"(async\s+)?function\s+(middleware|proxy)\b", text):
        m = NEXT_MATCHER.search(text)
        matcher = re.sub(r"\s+", " ", m.group(1))[:160] if m else "every route"
        check = "checks a session or token" if authed else "no session or token check seen"
        name = "proxy" if "proxy." in rel.rsplit("/", 1)[-1] else "middleware"
        r["auth_middleware"].append(f"{rel} Next.js {name} (matcher: {matcher}; {check})")


# Server Actions: a module-level "use server" makes every exported async function a public
# POST endpoint; an inline one makes that function one. Each must check auth itself.
USE_SERVER_FILE = re.compile(r"""\A(?:\s*(?://[^\n]*|/\*.*?\*/))*\s*["']use server["']""", re.S)
USE_SERVER_INLINE = re.compile(r"""^\s*["']use server["']""")
EXPORTED_FN = re.compile(r"^\s*export\s+(?:default\s+)?(?:async\s+function\s+(\w+)|"
                         r"const\s+(\w+)\s*=\s*async\b)")
FN_HEAD = re.compile(r"(?:async\s+function\s+(\w+)|(?:const|let)\s+(\w+)\s*=\s*async\b)")


def _server_actions(f, r: dict) -> None:
    authed = bool(NEXT_AUTH.search(f.text))
    found = []
    if USE_SERVER_FILE.search(f.text):
        found = [(i, m.group(1) or m.group(2)) for i, line in enumerate(f.lines, 1)
                 for m in [EXPORTED_FN.search(line)] if m]
    else:
        for i, line in enumerate(f.lines, 1):
            if USE_SERVER_INLINE.search(line):
                head = next((m for j in range(i - 1, max(0, i - 4), -1)
                             for m in [FN_HEAD.search(f.lines[j - 1])] if m), None)
                found.append((i, (head.group(1) or head.group(2)) if head else "inline action"))
    for i, name in found:
        label = f"{f.rel}:{i} ACTION {name} (Next.js Server Action: a public POST endpoint)"
        r["routes_total"] += 1
        r["routes"].append(label)
        if not authed:
            r["routes_no_auth"].append(label)


class NextJs(Detector):
    name = "nextjs"

    def wants(self, f) -> bool:
        return f.is_js and ("route." in f.name or "/pages/" in "/" + f.rel
                            or bool(NEXT_MIDDLEWARE_FILE.search(f.rel))
                            or "use server" in f.text)

    def file(self, f, r: dict) -> None:
        if "use server" in f.text:
            _server_actions(f, r)
        _next_js(f.rel, f.text, f.lines, r)
