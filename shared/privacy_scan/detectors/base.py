"""The detector interface. A detector covers one framework, ecosystem or concern (Next.js,
Express, schedulers, infrastructure code, agent configuration, ...). To add one, see
detectors/__init__.py."""

from __future__ import annotations


class Repo:
    """Repository-wide facts, gathered from every file's result, for Detector.finish."""

    def __init__(self) -> None:
        self.flags: set[str] = set()        # facts detectors set with r["flags"].add(...)
        self.routes: list[str] = []         # every route found: "rel:line METHOD /path"
        self.third_parties: set[str] = set()  # service kinds seen (kinds.THIRD_PARTY keys)
        self.files: set[str] = set()        # every file whose text was read


class Detector:
    """Subclass, set the class attributes, override what you need, and register an instance.

    file() runs once per file, possibly in a worker process: read `f` (a files.FileInfo) and
    append lead strings to r[key] for keys you declared in `lists` or the core keys below.
    Leads start with "rel:line" (or "rel:" for a whole file), cite checklist IDs in brackets,
    and never contain secret or personal values. Put repository-wide facts in r["flags"] (a
    set of strings) and every route you find in r["routes"] as "rel:line METHOD /path".

    finish() runs once in the main process after all files, with `out` (the merged lists)
    and `repo` (a Repo): use it for leads about something missing from the whole repository.

    Core keys any detector may append to: routes_no_auth, auth_middleware, config_risks,
    logs_with_pii, scheduled_jobs, iac_risks, secrets.
    """

    name = "?"
    #: New result keys this detector fills, each a list of lead strings.
    lists: tuple[str, ...] = ()
    #: (order, title, key) for the markdown report. Core sections use orders 10-300 in steps
    #: of 10 (see report.CORE_SECTIONS); pick a number between two to place yours.
    sections: tuple[tuple[int, str, str], ...] = ()
    include_tests = False  # also run on test files
    include_docs = False   # also run on .md files

    def wants(self, f) -> bool:
        """Cheap filter on the path or text, checked before file()."""
        return True

    def file(self, f, r: dict) -> None:
        pass

    def finish(self, out: dict, repo: Repo) -> None:
        pass

    def markdown(self, result: dict) -> list[str]:
        """Extra report lines (a "## Title" and bullets) placed after the list sections."""
        return []
