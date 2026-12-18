"""Browser-side code: web storage, tokens in storage, browser features that send data to a
cloud service, HTML injection sinks, external scripts and stylesheets, and where a
Content-Security-Policy is set (C6, C7, C8, G1, J1)."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from .base import Detector

# Browser side (C6, C8, J1, G1).
CLIENT_STORE = re.compile(r"(localStorage|sessionStorage|\bstorage|localforage)\.setItem\s*\(|"
                          r"indexedDB\.open\s*\(|document\.cookie\s*=")
KEY_HAS_IDENTITY = re.compile(r"setItem\s*\(\s*`[^`]*\$\{[^}]*(email|phone|user|name)[^}]*\}|"
                              r"setItem\s*\([^,]*\+\s*\w*(email|phone|user|name)", re.I)
TOKEN_IN_STORAGE = re.compile(r"(localStorage|sessionStorage)\.setItem\s*\(\s*['\"`]"
                              r"[^'\"`]*(token|jwt|auth|session|api_?key|secret)", re.I)
# Client state libraries that persist to localStorage (zustand persist, redux-persist).
PERSIST_STORE = re.compile(r"\bpersist\s*\(|createJSONStorage\s*\(|persistReducer\s*\(")
BROWSER_PROCESSOR = re.compile(r"webkitSpeechRecognition|new\s+SpeechRecognition|"
                               r"speechSynthesis\.speak|navigator\.geolocation|getUserMedia")
XSS_SINK = re.compile(r"dangerouslySetInnerHTML|\.innerHTML\s*=|\bv-html\b|"
                      r"bypassSecurityTrust")
# The HTML is a fixed string or an UPPER_CASE constant: nothing from a user can reach it.
XSS_CONSTANT = re.compile(r"__html\s*:\s*(?:([\"'])(?:(?!\$\{)[^\n])*?\1|`[^`$]*`|"
                          r"[A-Z][A-Z0-9_]{2,}\b(?!\s*[.\[(+]))|"
                          r"\.innerHTML\s*=\s*([\"'])[^\"'+$]*\2\s*;?\s*$")
# Where a Content-Security-Policy applies to the whole app, not to one response.
CSP_APP_FILE = re.compile(r"(^|/)(next\.config\.\w+|(middleware|proxy)\.(js|jsx|ts|tsx|mjs)|"
                          r"Caddyfile[\w.-]*|[\w.-]*\.conf|vercel\.json|netlify\.toml|_headers|"
                          r"firebase\.json|staticwebapp\.config\.json|[\w.-]*\.html?)$")
CSP_APP_CODE = re.compile(r"helmet\s*\(|contentSecurityPolicy|http-equiv\s*=\s*[\"']"
                          r"content-security-policy|add_middleware|@app\.middleware|"
                          r"app\.use\s*\(|after_request|SecurityMiddleware|CSP_DEFAULT_SRC", re.I)
# A <script> or <link> tag (bounded, so a huge unclosed tag cannot backtrack), then its URL.
# Only the host name is ever printed: a URL can carry credentials or keys.
CSS_IMPORT = re.compile(r"@import\s+(?:url\(\s*)?[\"']?((?:https?:)?//[^\"')\s;]{1,2000})", re.I)
EXTERNAL_TAG = re.compile(r"<(script|link)\b([^<>]{0,4000})>", re.I)
TAG_URL = re.compile(r"\b(?:src|href)\s*=\s*[\"']((?:https?:)?//[^\"'\s]{1,2000})[\"']", re.I)
# Front-end frameworks whose pages are built from JS, not .html files (CSP lives in their config).
WEB_APP_FILE = re.compile(r"(^|/)(next\.config\.\w+|vite\.config\.\w+|nuxt\.config\.\w+|"
                          r"svelte\.config\.\w+|angular\.json|remix\.config\.\w+|"
                          r"astro\.config\.\w+|gatsby-config\.\w+)$")
CSP = re.compile(r"Content-Security-Policy", re.I)
CSP_SCRIPT_SRC = re.compile(r"script-src\s+([^;\"`\n]{1,200})", re.I)
BROWSER_HINT = re.compile(r"setItem|indexedDB|cookie|Speech|geolocation|getUserMedia|innerHTML|"
                          r"InnerHTML|v-html|bypassSecurity|persist|createJSONStorage")
STYLE_EXT = (".css", ".scss", ".sass", ".less")


def _external_resources(rel: str, text: str) -> list[str]:
    found = []
    for m in EXTERNAL_TAG.finditer(text):
        um = TAG_URL.search(m.group(2))
        if not um:
            continue
        url = um.group(1)
        host = urlsplit(url if not url.startswith("//") else "https:" + url).hostname or "?"
        line = text.count("\n", 0, m.start()) + 1
        sri = "integrity" in m.group(2).lower()
        found.append(f"{rel}:{line} {m.group(1).lower()} from {host}"
                     + ("" if sri else " (no integrity attribute)"))
    return found


def _css_imports(rel: str, text: str) -> list[str]:
    found = []
    for m in CSS_IMPORT.finditer(text):
        url = m.group(1)
        host = urlsplit(url if not url.startswith("//") else "https:" + url).hostname or "?"
        found.append(f"{rel}:{text.count(chr(10), 0, m.start()) + 1} css @import from {host}")
    return found


class Browser(Detector):
    name = "browser"
    lists = ("client_storage", "storage_key_identity", "token_in_storage", "browser_processors",
             "xss_sinks", "external_resources", "csp_found")
    sections = (
        (170, "Browser storage writes (C6, C8)", "client_storage"),
        (180, "Browser storage keys built from identity (C6, C8)", "storage_key_identity"),
        (190, "Auth tokens in web storage (C8)", "token_in_storage"),
        (200, "Browser features that send data to a cloud service or capture devices (G1, C8)",
         "browser_processors"),
        (210, "HTML injection sinks (C7, C8)", "xss_sinks"),
        (220, "External scripts and stylesheets (G1, J1, C8)", "external_resources"),
    )

    def file(self, f, r: dict) -> None:
        rel, text = f.rel, f.text
        html = rel.endswith((".html", ".htm"))
        if html or WEB_APP_FILE.search(rel):
            r["flags"].add("web_app")
        if html:
            r["external_resources"] += _external_resources(rel, text)
        elif rel.endswith(STYLE_EXT):
            r["external_resources"] += _css_imports(rel, text)
        if CSP.search(text):
            m = CSP_SCRIPT_SRC.search(text)
            app_wide = bool(CSP_APP_FILE.search(rel) or CSP_APP_CODE.search(text))
            r["csp_found"].append(rel + (f": script-src {m.group(1).strip()}" if m else "")
                                  + ("" if app_wide else " [one route or response only: not "
                                                          "the app's policy]"))
        if not BROWSER_HINT.search(text):
            return
        lines = f.lines
        for i, line in enumerate(lines, 1):
            if not BROWSER_HINT.search(line):
                continue
            if CLIENT_STORE.search(line):
                r["client_storage"].append(f"{rel}:{i}")
            elif f.is_js and PERSIST_STORE.search(line):
                r["client_storage"].append(f"{rel}:{i} (persisted client state)")
            if KEY_HAS_IDENTITY.search(line):
                r["storage_key_identity"].append(f"{rel}:{i}")
            if TOKEN_IN_STORAGE.search(line):
                r["token_in_storage"].append(f"{rel}:{i}")
            if BROWSER_PROCESSOR.search(line):
                r["browser_processors"].append(f"{rel}:{i}")
            if XSS_SINK.search(line) and not XSS_CONSTANT.search(" ".join(lines[i - 1:i + 2])):
                r["xss_sinks"].append(f"{rel}:{i}")

    def markdown(self, result: dict) -> list[str]:
        if not result.get("web_app"):
            return []
        found = result["csp_found"]
        lines = ["", "## Content-Security-Policy (C8)", ""]
        lines += ([f"- set in {x}" for x in found] if found else
                  ["- not detected in the repository (check the host or CDN config)"])
        if found and all("[one route" in x for x in found):
            lines.append("- no app-wide policy found: the ones above cover single responses")
        return lines
