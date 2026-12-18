"""scan(): walk the repository, run the file pass and the Python route pass, merge the
results in file order, run each detector's finish(), and cap the lists."""

from __future__ import annotations

import os
import re
from collections import defaultdict

from . import profile
from .analyse import ALL_LISTS, TABLE_SKIP, analyse_all
from .data_files import (EXAMPLE_ENV, SECRET_FILE, describe_secret_file, gitignore_exceptions,
                         public_files, tracked_data_files)
from .detectors import REGISTRY, Repo
from .files import iter_files
from .gitread import CONSUMER_EMAIL_GIT, git, git_tracked, history_refused
from .routes_python import OPEN_BY_DESIGN, py_auth_aliases, py_auth_helpers, routes_all

#: Every list in the result: the core's, the detectors', and the repository-level ones.
LIST_KEYS = [k for k in ALL_LISTS if k != "routes"] + [
    "untracked_scanned", "tracked_data", "gitignore_exceptions", "public_files",
    "personal_emails", "regions", "tables_not_in_deletion"]

UNTRACKED_TAG = " [not in git: a local or generated file]"


LEAD_PATH = re.compile(r"([^\s:]+)")


def _tag_untracked(entry: str, not_in_git: set) -> str:
    m = LEAD_PATH.match(entry)
    return entry + UNTRACKED_TAG if m and m.group(1) in not_in_git else entry


def tables_not_deleted(tables: dict, deletion_words: set) -> list[str]:
    """Tables with personal columns that no deletion code names, directly or through an
    ON DELETE CASCADE from a table it does name. Tables whose definition shows columns and none
    of them personal are counted, not listed."""
    memo: dict = {}

    def covered(name: str, seen: frozenset = frozenset()) -> bool:
        if name in memo:
            return memo[name]
        where, cls, (columns, personal, cascades) = tables[name]
        ok = name in deletion_words or bool(cls and cls in deletion_words) or any(
            parent in tables and parent not in seen and covered(parent, seen | {name})
            for parent in cascades)
        memo[name] = ok
        return ok

    out, impersonal = [], 0
    for name, (where, cls, (columns, personal, cascades)) in sorted(tables.items()):
        if covered(name):
            continue
        if columns and not personal:
            impersonal += 1
            continue
        out.append(f"{name} (defined at {where})")
    if impersonal:
        out.append(f"(plus {impersonal} tables with no personal-looking columns, not listed)")
    return out


def top(counter: dict, cap: int) -> list:
    return [f"{k} ({v})" for k, v in sorted(counter.items(), key=lambda kv: -kv[1])[:cap]]


def scan(root: str, cap: int, extra: dict | None = None, use_git: bool = True,
         git_history: bool = False, jobs: int = 1, profile_name: str | None = None) -> dict:
    if profile_name:
        profile.use(profile_name)
    profile_name = profile.active().name
    root = os.path.realpath(root)
    out: dict = {key: [] for key in ALL_LISTS}
    out.update({"pii_by_kind": defaultdict(lambda: defaultdict(int)),
                "third_parties": defaultdict(set), "deletion_code": defaultdict(int),
                "consent_code": defaultdict(int), "personal_emails": defaultdict(int),
                "routes_total": 0, "files_scanned": 0})
    repo = Repo()
    regions: dict = defaultdict(set)
    tables: dict = {}
    deletion_words: set = set()
    has_deletion_file = False
    deletion_hits = 0
    tracked = git_tracked(root) if use_git else None
    refused = history_refused(root) if (use_git and git_history) else "not requested"
    history = not refused
    py_modules: dict = {}  # rel -> summary from analyse_file
    paths: dict = {}

    items = []
    for path, rel, content in iter_files(root):
        if SECRET_FILE.search(rel) and not EXAMPLE_ENV.search(rel):
            out["secrets"].append(describe_secret_file(root, path, rel, tracked, history))
        if content:
            items.append((path, rel))
            paths[rel] = path

    for r in analyse_all(items, jobs, extra, profile_name):
        if r is None:
            continue
        rel = r["rel"]
        out["files_scanned"] += 1
        repo.files.add(rel)
        repo.flags |= r["flags"]
        if r["tree"] is not None:
            py_modules[rel] = r["tree"]
        for kind, n in r["pii"].items():
            out["pii_by_kind"][kind][rel] += n
        for kind in sorted(r["third"]):
            out["third_parties"][kind].add(rel)
        if r["personal_emails"]:
            out["personal_emails"][rel] += r["personal_emails"]
        has_deletion_file |= r["del_file"]
        deletion_words |= r["deletion_words"]
        deletion_hits += r["deletion_hits"]
        for name, where, cls, info in r["tables"]:
            if name not in TABLE_SKIP and name not in tables:
                tables[name] = (where, cls, info)
        for region, files in r["regions"].items():
            regions[region] |= files
        if r["deletion_code"]:
            out["deletion_code"][rel] += r["deletion_code"]
        if r["consent_code"]:
            out["consent_code"][rel] += r["consent_code"]
        out["routes_total"] += r["routes_total"]
        for key in ALL_LISTS:
            out[key] += r[key]

    aliases = (py_auth_aliases({rel: m["assigns"] for rel, m in py_modules.items()})
               | py_auth_helpers([m["funcs"] for m in py_modules.values()]))
    mounts: dict = {}
    for m in py_modules.values():
        for key, prefix in m["mounts"]:
            mounts.setdefault(tuple(key), prefix)
    route_items = [(paths[rel], rel) for rel in py_modules]
    for routes, unauth, middleware in routes_all(route_items, jobs, aliases, mounts):
        out["routes"] += routes
        out["routes_total"] += len(routes)
        out["routes_no_auth"] += unauth
        out["auth_middleware"] += middleware
    open_routes = [x for x in out["routes_no_auth"] if OPEN_BY_DESIGN.search(x)]
    out["routes_no_auth"] = [x for x in out["routes_no_auth"] if not OPEN_BY_DESIGN.search(x)]
    if open_routes:
        out["routes_no_auth"].append(f"(plus {len(open_routes)} root or health routes, "
                                     f"open by design)")

    repo.routes = out["routes"]
    repo.third_parties = set(out["third_parties"])
    for d in REGISTRY:
        try:
            d.finish(out, repo)
        except Exception as exc:  # noqa: BLE001 - one detector's bug must not stop the scan
            out["detector_errors"].append(f"detector {d.name} failed in finish "
                                          f"({type(exc).__name__})")

    out["regions"] = [f"{r}: {', '.join(sorted(files)[:6])}"
                      for r, files in sorted(regions.items())]
    if tables and not has_deletion_file and deletion_hits < 3:
        out["tables_not_in_deletion"] = [
            f"{len(tables)} tables defined here and no deletion or retention module found: "
            f"compare them with the deletion code in the other repositories"]
    elif deletion_words:
        out["tables_not_in_deletion"] = tables_not_deleted(tables, deletion_words)
    else:
        out["tables_not_in_deletion"] = []
    if tables and "llm" in repo.third_parties:
        out["tables_not_in_deletion"].append(
            "tables an agent framework or library creates at run time (runs, events, "
            "checkpoints, conversation memory, vector stores) are not visible here: list them "
            "from the running database")
    out["personal_emails"] = [f"{k} ({v})" for k, v in
                              sorted(out["personal_emails"].items(), key=lambda kv: -kv[1])]
    if history and tracked is not None:
        hist = git(root, "log", "--all", "--no-show-signature", "--no-textconv", "--no-ext-diff",
                   "-i", "-E", f"-G{CONSUMER_EMAIL_GIT}", "--format=%h")
        if hist and hist.strip():
            n = len(hist.split())
            out["personal_emails"].append(
                f"git history: {n} commit(s) add or remove consumer-domain email addresses "
                f"(git log -i -E -G '<pattern>' to locate; values not shown)")
    _label_untracked(out, paths, tracked)
    out["tracked_data"] = tracked_data_files(root, tracked)
    out["gitignore_exceptions"] = gitignore_exceptions(root)
    out["public_files"] = public_files(root)
    out["git"] = tracked is not None
    out["git_history"] = "swept" if history else refused
    out["web_app"] = "web_app" in repo.flags
    return finalize(out, cap)


def _label_untracked(out: dict, paths: dict, tracked: set | None) -> None:
    """Group the files git does not track, and tag leads that come from them."""
    out["untracked_scanned"] = []
    if tracked is None:
        return
    untracked: dict = defaultdict(int)
    not_in_git = {rel for rel in paths if rel not in tracked}
    for rel in not_in_git:
        parts = rel.split("/")
        untracked["/".join(parts[:2]) + "/" if len(parts) > 2 else
                  (parts[0] + "/" if len(parts) == 2 else parts[0])] += 1
    out["untracked_scanned"] = [f"{k} ({v} files)" for k, v in
                                sorted(untracked.items(), key=lambda kv: (-kv[1], kv[0]))]
    for key in LIST_KEYS:
        if key in out and key not in ("untracked_scanned", "regions", "public_files"):
            out[key] = [_tag_untracked(x, not_in_git) for x in out[key]]
    for v in out["pii_by_kind"].values():
        for rel in list(v):
            if rel in not_in_git:
                v[rel + " [not in git]"] = v.pop(rel)


def finalize(out: dict, cap: int) -> dict:
    result = {
        "files_scanned": out["files_scanned"],
        "git": out["git"],
        "git_history": out["git_history"],
        "web_app": out["web_app"],
        "routes_total": out["routes_total"],
        "pii_by_kind": {k: {"files": len(v), "top": top(v, cap)}
                        for k, v in out["pii_by_kind"].items()},
        "third_parties": {k: sorted(v)[:cap] for k, v in sorted(out["third_parties"].items())},
        "deletion_code": top(out["deletion_code"], cap),
        "consent_code": top(out["consent_code"], cap),
    }
    for key in LIST_KEYS:
        result[key] = out[key][: cap * 3]
        result[key + "_total"] = len(out[key])
    return result
