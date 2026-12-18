"""Registered detectors, run in this order on every file.

Adding a framework or ecosystem (say Django, Spring, Laravel, Kubernetes, Pulumi):
1. Copy the closest module here (nextjs.py for a web framework, infra.py for deployment
   code, agents.py for an AI runtime) to a new module, and subclass detectors.base.Detector.
2. Keep wants() cheap (a path or extension test, or one regex on the text) so files it cannot
   apply to cost nothing.
3. Add an instance to REGISTRY below.
4. Add tests in tests/test_scan.py with a small synthetic fixture: one for a lead it must find,
   one for noise it must not report.
5. If the framework changes how the review is done (where auth lives, where data is stored),
   add a stack note in references/stacks/ and list it in references/stacks/README.md.
Patterns and lead texts may cite only checklist IDs that exist (a test checks this).
"""

from __future__ import annotations

from .agents import AgentConfig
from .audit import AuditMiddleware
from .base import Detector, Repo
from .browser import Browser
from .express import Express
from .infra import Infrastructure
from .nextjs import NextJs
from .redaction import Redaction
from .schedules import Schedules

REGISTRY: list[Detector] = [
    Browser(),
    NextJs(),
    Express(),
    Schedules(),
    Infrastructure(),
    AgentConfig(),
    AuditMiddleware(),
    Redaction(),
]

__all__ = ["REGISTRY", "Detector", "Repo"]
