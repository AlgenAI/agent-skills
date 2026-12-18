"""Python web routes (FastAPI, Starlette, Flask, Django-Ninja style decorators) read with ast,
in two passes: module summaries first (auth helpers and aliases, router mounts across
modules), then each module's routes with that context."""

from __future__ import annotations

import ast
import re

from .files import read_text
from .workers import PARALLEL_MIN_FILES

# Routes (C2).
OPEN_BY_DESIGN = re.compile(r" (GET|HEAD|API_ROUTE|ADD_API_ROUTE) (/|(/[\w.{}-]+)*/(health\w*|"
                            r"ready\w*|live\w*|ping|healthcheck|status))$", re.I)
AUTH_NAME = re.compile(r"auth|user|login|permission|\bperm|token|session|require|verify|guard|"
                       r"role|scope|principal|current|api_?key|bearer|admin|protect|access|"
                       r"security|jwt|oauth|claims|identity|signed|service_?key", re.I)
PY_ROUTE_METHODS = {"get", "post", "put", "patch", "delete", "api_route", "route", "websocket",
                    "head", "options"}


def _names_in(node: ast.AST) -> set[str]:
    return ({n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
            | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)})


def _has_auth_depends(node: ast.AST, aliases: frozenset | set = frozenset()) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            fn = ast.unparse(n.func).split(".")[-1]
            if fn in {"Depends", "Security"} and n.args:
                arg = n.args[0]
                if AUTH_NAME.search(ast.unparse(arg)) or _names_in(arg) & aliases:
                    return True
    return False


def py_auth_aliases(trees: dict) -> set[str]:
    """Module-level names that stand for auth: X = Depends(get_current_user),
    READ = RequiresPermission("x"), CurrentUser = Annotated[User, Depends(...)]."""
    aliases: set[str] = set()
    for _ in range(3):  # resolve short chains (A = Requires(...); B = Depends(A))
        before = len(aliases)
        for tree in trees.values():
            for node in getattr(tree, "body", []):
                if isinstance(node, ast.Assign):
                    targets, value = node.targets, node.value
                elif isinstance(node, ast.AnnAssign) and node.value is not None:
                    targets, value = [node.target], node.value
                else:
                    continue
                auth_call = (isinstance(value, ast.Call)
                             and AUTH_NAME.search(ast.unparse(value.func).split(".")[-1]))
                if auth_call or _has_auth_depends(value, aliases):
                    aliases |= {t.id for t in targets if isinstance(t, ast.Name)}
        if len(aliases) == before:
            break
    return aliases


AUTH_BODY_CALL = re.compile(r"^(require_\w+|authenticate\w*|authori[sz]e\w*|verify_\w+|"
                            r"check_\w*(auth|perm|access|token|signature|key)\w*|"
                            r"compare_digest|validate_\w*(token|signature|key)\w*)$", re.I)


def _raises_unauthorised(fn: ast.AST) -> bool:
    """True when a function raises or returns 401 or 403 itself (an inline auth check)."""
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and any(
                kw.arg == "status_code" and re.search(r"\b(401|403)\b|HTTP_40[13]",
                                                      ast.unparse(kw.value))
                for kw in n.keywords):
            return True
        if isinstance(n, ast.Raise) and n.exc is not None:
            text = ast.unparse(n.exc)
            if re.search(r"\b(401|403)\b|HTTP_401|HTTP_403|Unauthori[sz]ed|Forbidden|"
                         r"PermissionDenied|AuthenticationFailed", text):
                return True
    return False


def _body_authed(fn: ast.AST, aliases: set[str]) -> bool:
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            name = ast.unparse(n.func).split(".")[-1]
            if AUTH_BODY_CALL.match(name) or name in aliases:
                return True
    return _raises_unauthorised(fn)


def py_func_summary(tree: ast.AST) -> list[tuple[str, bool, frozenset]]:
    """(name, raises 401/403 itself, names it calls) for each module-level function: all that
    py_auth_helpers needs, small enough to send back from a worker process."""
    out = []
    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls = frozenset(ast.unparse(n.func).split(".")[-1] for n in ast.walk(node)
                              if isinstance(n, ast.Call))
            out.append((node.name, _raises_unauthorised(node), calls))
    return out


def py_auth_helpers(summaries: list) -> set[str]:
    """Module-level functions that raise 401 or 403, or call one that does: calling one is an
    auth check. Followed by name across modules, a few levels deep. Takes py_func_summary
    output for every module."""
    funcs = [f for summary in summaries for f in summary]
    helpers = {name for name, raises, _ in funcs if raises}
    for _ in range(3):
        before = len(helpers)
        for name, _, calls in funcs:
            if name not in helpers and calls & helpers:
                helpers.add(name)
        if len(helpers) == before:
            break
    return helpers


def py_module_assigns(tree: ast.AST) -> ast.Module:
    """The module-level assignments only: what py_auth_aliases reads."""
    body = [n for n in getattr(tree, "body", []) if isinstance(n, (ast.Assign, ast.AnnAssign))]
    return ast.Module(body=body, type_ignores=[])


def _deps_authed(call: ast.Call, aliases: set[str]) -> bool:
    return any(kw.arg == "dependencies" and (_has_auth_depends(kw.value, aliases)
                                             or bool(_names_in(kw.value) & aliases))
               for kw in call.keywords)


def _str_kw(call: ast.Call, *names: str) -> str:
    for kw in call.keywords:
        if (kw.arg in names and isinstance(kw.value, ast.Constant)
                and isinstance(kw.value.value, str)):
            return kw.value.value
    return ""


def module_stem(rel: str) -> str:
    parts = rel[:-3].split("/") if rel.endswith(".py") else rel.split("/")
    return parts[-2] if parts[-1] == "__init__" and len(parts) > 1 else parts[-1]


def py_include_prefixes(trees: dict) -> dict:
    """(module name, router variable) -> prefix given where another module mounts that router:
    app.include_router(users.router, prefix="/api/users") or
    app.register_blueprint(bp, url_prefix=...). Imports are followed by module name only, so a
    name used by two modules may get the wrong prefix; the file and line stay exact."""
    found: dict = {}
    for tree in trees.values():
        for key, prefix in py_mounts_in(tree):
            found.setdefault(key, prefix)
    return found


def py_mounts_in(tree: ast.AST) -> list[tuple[tuple, str]]:
    """The include_router / register_blueprint prefixes one module sets, in source order."""
    found: list = []
    imports: dict = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            last = (node.module or "").split(".")[-1]
            for alias in node.names:
                imports[alias.asname or alias.name] = (last, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name.split(".")[-1]] = (
                    alias.name.split(".")[-1], None)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("include_router", "register_blueprint")
                and node.args):
            continue
        prefix = _str_kw(node, "prefix", "url_prefix")
        arg, key = node.args[0], None
        if not prefix:
            continue
        if isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name):
            mod = imports.get(arg.value.id)
            stem = (mod[1] or mod[0]) if mod else arg.value.id
            key = (stem, arg.attr)
        elif isinstance(arg, ast.Name) and arg.id in imports:
            key = imports[arg.id]
        if key and key[1]:
            found.append((key, prefix))
    return found


def py_routes(rel: str, tree: ast.AST, aliases: set[str],
              mounts: dict | None = None) -> tuple[list, list, list]:
    """Return (all routes, routes with no auth signal, auth middleware sites) for one module.
    Paths carry the router's own prefix (APIRouter(prefix=...), Blueprint(url_prefix=...)) and
    the prefix it is mounted with elsewhere (py_include_prefixes)."""
    mounts = mounts or {}
    stem = module_stem(rel)
    authed_routers: set[str] = set()
    router_prefix: dict = {}
    middleware: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            if _deps_authed(node.value, aliases):
                authed_routers |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            own = _str_kw(node.value, "prefix", "url_prefix")
            for t in node.targets:
                if isinstance(t, ast.Name):
                    router_prefix[t.id] = mounts.get((stem, t.id), "") + own
        if isinstance(node, ast.Call):
            fn = ast.unparse(node.func)
            if fn.endswith("add_middleware") and node.args and AUTH_NAME.search(
                    ast.unparse(node.args[0])):
                middleware.append(f"{rel}:{node.lineno} add_middleware")
            if fn.endswith("include_router") and _deps_authed(node, aliases):
                middleware.append(f"{rel}:{node.lineno} include_router with dependencies")
        if isinstance(node, ast.ClassDef) and AUTH_NAME.search(node.name) and any(
                "Middleware" in ast.unparse(b) for b in node.bases):
            middleware.append(f"{rel}:{node.lineno} class {node.name}")

    def func_authed(fn) -> bool:
        args = fn.args
        parts = list(args.defaults) + [d for d in args.kw_defaults if d is not None]
        parts += [a.annotation for a in args.args + args.kwonlyargs if a.annotation is not None]
        return (any(_has_auth_depends(p, aliases) or _names_in(p) & aliases for p in parts)
                or _body_authed(fn, aliases))

    routes, unauth = [], []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            route_decos, other_auth = [], False
            for d in node.decorator_list:
                call = d if isinstance(d, ast.Call) else None
                target = call.func if call else d
                if isinstance(target, ast.Attribute) and target.attr in PY_ROUTE_METHODS and call:
                    route_decos.append((target, call))
                elif AUTH_NAME.search(ast.unparse(target)):
                    other_auth = True
            for target, call in route_decos:
                path = ast.unparse(call.args[0]).strip("'\"") if call.args else "?"
                owner = target.value.id if isinstance(target.value, ast.Name) else ""
                path = router_prefix.get(owner, mounts.get((stem, owner), "")) + path
                authed = (other_auth or ast.unparse(target.value) in authed_routers
                          or func_authed(node) or _deps_authed(call, aliases))
                label = f"{rel}:{node.lineno} {target.attr.upper()} {path}"
                routes.append(label)
                if not authed:
                    unauth.append(label)
        elif isinstance(node, ast.Call) and ast.unparse(node.func).endswith("add_api_route"):
            path = ast.unparse(node.args[0]).strip("'\"") if node.args else "?"
            label = f"{rel}:{node.lineno} add_api_route {path}"
            routes.append(label)
            if not _deps_authed(node, aliases):
                unauth.append(label)
    return routes, unauth, middleware


_ROUTE_CONTEXT: dict = {}


def _init_routes(aliases: set, mounts: dict) -> None:
    _ROUTE_CONTEXT["aliases"], _ROUTE_CONTEXT["mounts"] = aliases, mounts


def _routes_item(item: tuple) -> tuple:
    path, rel = item
    text = read_text(path)
    try:
        tree = ast.parse(text) if text is not None else None
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        tree = None
    if tree is None:
        return [], [], []
    return py_routes(rel, tree, _ROUTE_CONTEXT["aliases"], _ROUTE_CONTEXT["mounts"])


def routes_all(items: list, jobs: int, aliases: set, mounts: dict) -> list:
    """py_routes for every Python module, in order, in worker processes when worthwhile."""
    _init_routes(aliases, mounts)
    if jobs > 1 and len(items) >= PARALLEL_MIN_FILES // 2:
        try:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=jobs, initializer=_init_routes,
                                     initargs=(aliases, mounts)) as ex:
                return list(ex.map(_routes_item, items, chunksize=8))
        except Exception:  # noqa: BLE001 - sandboxes may forbid processes; fall back
            pass
    return [_routes_item(item) for item in items]
