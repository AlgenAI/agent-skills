"""AI agent runtime configuration (agent.yaml): housekeeping that purges old runs, events and
conversations (E2, M3)."""

from __future__ import annotations

import re

from .base import Detector

# Agent configuration: housekeeping (purging old runs, events, conversations) must be configured.
AGENT_CONFIG = re.compile(r"(^|/)agents?\.ya?ml$")
MAINTENANCE_BLOCK = re.compile(r"(?m)^\s*maintenance\s*:")
MAINTENANCE_OFF = re.compile(r"(?m)^\s*maintenance\s*:\s*(false|off|null|~)?\s*$\n"
                             r"(?:[ \t]+[^\n]*\n){0,6}?[ \t]+enabled\s*:\s*(false|off|no)\b|"
                             r"^\s*maintenance\s*:\s*(false|off|null|~)\s*$", re.I | re.M)


class AgentConfig(Detector):
    name = "agent-config"

    def wants(self, f) -> bool:
        return bool(AGENT_CONFIG.search(f.rel))

    def file(self, f, r: dict) -> None:
        off = MAINTENANCE_OFF.search(f.text)
        if off:
            r["config_risks"].append(
                f"{f.rel}:{f.line_of(off.start())} agent runtime housekeeping turned off: old "
                f"runs, events and conversations are not purged (E2, M3)")
        elif not MAINTENANCE_BLOCK.search(f.text):
            r["config_risks"].append(
                f"{f.rel}: no maintenance: block: if the agent runtime purges old runs, events "
                f"and conversations only when configured, they are kept indefinitely (E2, M3)")
