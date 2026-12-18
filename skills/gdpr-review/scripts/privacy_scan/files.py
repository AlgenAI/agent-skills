"""Reading a repository safely: which files, how to open them, how to split them.

Nothing here follows a symlink, opens anything but a regular file, or blocks on a pipe.
"""

from __future__ import annotations

import os
import re
import stat

SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "env", "__pycache__", ".next", "dist", "build",
    "out", "target", "vendor", ".mypy_cache", ".pytest_cache", ".ruff_cache", "coverage",
    ".terraform", ".idea", ".vscode", "site-packages", ".turbo", ".cache",
    ".aws-sam", "cdk.out", ".serverless", ".svelte-kit", ".nuxt", ".output", ".vercel",
}
CODE_EXT = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".rb", ".php",
    ".cs", ".rs", ".swift", ".dart", ".sql", ".prisma", ".graphql", ".yaml", ".yml", ".toml",
    ".json", ".env", ".ini", ".cfg", ".conf", ".tf", ".html", ".htm", ".vue", ".svelte", ".sh",
    ".md",
    ".template", ".tpl", ".example", ".sample", ".j2", ".tfvars", ".properties",
    ".css", ".scss", ".sass", ".less", ".timer", ".service",
}
# Files without a telling extension that are still read.
CONTENT_NAMES = re.compile(r"^(Dockerfile|Procfile|crontab|Caddyfile[\w.-]*)$")
MAX_BYTES = 1_000_000
JS_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte")
# Infrastructure as code (C1, C4, C5, G3).
IAC_EXT = (".tf", ".tf.json", ".yml", ".yaml", ".json", ".template", ".tfvars")
TEST_PART = re.compile(r"(^|/)(tests?|__tests__|spec|specs|e2e|cypress|playwright)/|"
                       r"(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$")


def is_test(rel: str) -> bool:
    return bool(TEST_PART.search(rel))


def is_regular(path: str) -> bool:
    """A regular file, not a symlink, pipe, socket or device (a pipe would block a read)."""
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def inside(root: str, path: str) -> bool:
    """True when the real path (all symlinks resolved, parents included) stays under root."""
    real = os.path.realpath(path)
    return real == root or real.startswith(root.rstrip(os.sep) + os.sep)


def iter_files(root: str):
    """(path, rel, read_content) for every regular file: content is read for code and config;
    other files are yielded only so their names can be checked (key files, for instance)."""
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in SKIP_DIRS and not d.startswith(".venv"))
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if not is_regular(path):
                continue
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            ext = os.path.splitext(name)[1].lower()
            content = (ext in CODE_EXT or name.startswith(".env") or name.endswith(".env")
                       or bool(CONTENT_NAMES.match(name)))
            yield path, rel, content


def read_bytes(path: str, limit: int = MAX_BYTES) -> bytes | None:
    """Read a regular file of at most `limit` bytes without following a symlink or blocking on
    a pipe: lstat first, open with O_NOFOLLOW and O_NONBLOCK where the platform has them, and
    check the opened descriptor is still a regular file."""
    if not is_regular(path):
        return None
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
            return None
        with os.fdopen(fd, "rb", closefd=False) as f:
            return f.read(limit + 1)
    except OSError:
        return None
    finally:
        os.close(fd)


def read_text(path: str) -> str | None:
    raw = read_bytes(path)
    if raw is None or len(raw) > MAX_BYTES:
        return None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if raw[:3] == b"\xef\xbb\xbf":
        raw = raw[3:]
    if b"\x00" in raw[:4096]:
        return None
    return raw.decode("utf-8", errors="replace")


def split_lines(text: str) -> list[str]:
    """Lines as an editor numbers them: split on \\n only (str.splitlines also splits on form
    feeds and other separators, which shifts line numbers), dropping a trailing \\r."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [x[:-1] if x.endswith("\r") else x for x in lines]


class FileInfo:
    """One file's text and the facts every check asks about it. Built once per file."""

    __slots__ = ("rel", "text", "lines", "name", "is_doc", "test", "is_js", "is_py", "is_iac")

    def __init__(self, rel: str, text: str) -> None:
        self.rel = rel
        self.text = text
        self.lines = split_lines(text)
        self.name = rel.rsplit("/", 1)[-1]
        self.is_doc = rel.endswith(".md")
        self.test = is_test(rel)
        self.is_js = rel.endswith(JS_EXT)
        self.is_py = rel.endswith(".py")
        self.is_iac = rel.endswith(IAC_EXT) and not self.is_doc

    def line_of(self, pos: int) -> int:
        """1-based line number of a character offset in the text."""
        return self.text.count("\n", 0, pos) + 1
