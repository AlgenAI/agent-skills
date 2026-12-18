"""Express-style JavaScript routers: app.get('/path', ...), router.post(...) (C2)."""

from __future__ import annotations

import re

from ..routes_python import AUTH_NAME
from .base import Detector

JS_ROUTE = re.compile(r"\b(app|router|\w+Router|server|api)\.(get|post|put|patch|delete|all)"
                      r"\(\s*(['\"`])([^'\"`]+)\3\s*,(.*)")


class Express(Detector):
    name = "express"

    def wants(self, f) -> bool:
        return not f.is_py and bool(JS_ROUTE.search(f.text))

    def file(self, f, r: dict) -> None:
        for i, line in enumerate(f.lines, 1):
            m = JS_ROUTE.search(line)
            if not m:
                continue
            r["routes_total"] += 1
            label = f"{f.rel}:{i} {m.group(2).upper()} {m.group(4)}"
            r["routes"].append(label)
            before_handler = re.split(r"async|function|=>|\(\s*req", m.group(5))[0]
            if not AUTH_NAME.search(before_handler):
                r["routes_no_auth"].append(label)
