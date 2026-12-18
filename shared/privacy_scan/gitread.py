"""Git, read safely: tracked files from .git/index in Python, and an opt-in hardened history
sweep. No git process starts unless the history sweep is requested."""

from __future__ import annotations

import os
import re
import struct
import subprocess

from .files import inside, read_bytes

CONSUMER_EMAIL_GIT = (r"[a-z0-9._%+-]+@(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|icloud|"
                      r"aol|proton|protonmail|rediffmail|zoho)\.(com|in|me)")


def git_dir(root: str) -> str | None:
    """The repository's git directory, from .git or a `gitdir:` file (worktrees, submodules)."""
    dot = os.path.join(root, ".git")
    if os.path.isdir(dot) and not os.path.islink(dot):
        return dot
    raw = read_bytes(dot, 4096)
    if raw and raw.startswith(b"gitdir:"):
        target = raw[7:].decode("utf-8", errors="replace").strip()
        target = os.path.normpath(os.path.join(root, target))
        return target if os.path.isdir(target) else None
    return None


def git_tracked(root: str) -> set[str] | None:
    """Paths in the git index, read in Python: no git process, so nothing the repository
    configures (hooks, fsmonitor, filters, signature programs) can run. Supports index versions
    2-4 with SHA-1 or SHA-256 object names. Returns None when there is no index or it uses a
    feature this reader does not follow (split index)."""
    gdir = git_dir(root)
    if gdir is None:
        return None
    if any(n.startswith("sharedindex.") for n in os.listdir(gdir)):
        return None
    config = (read_bytes(os.path.join(gdir, "config"), 1_000_000) or b"").lower()
    hash_len = 32 if re.search(rb"objectformat\s*=\s*sha256", config) else 20
    data = read_bytes(os.path.join(gdir, "index"), 512 * 1024 * 1024)
    if not data or len(data) < 12 or data[:4] != b"DIRC":
        return None
    version, count = struct.unpack(">II", data[4:12])
    if version not in (2, 3, 4):
        return None
    paths: set[str] = set()
    pos, prev = 12, b""
    fixed = 40 + hash_len  # ctime, mtime, dev, ino, mode, uid, gid, size, then the object name
    try:
        for _ in range(count):
            start = pos
            flags = struct.unpack(">H", data[pos + fixed:pos + fixed + 2])[0]
            pos += fixed + 2
            if version >= 3 and flags & 0x4000:
                pos += 2  # extended flags
            if version == 4:
                byte = data[pos]  # bytes to drop from the previous path: git's varint
                pos += 1
                strip = byte & 0x7F
                while byte & 0x80:
                    strip += 1
                    byte = data[pos]
                    pos += 1
                    strip = (strip << 7) + (byte & 0x7F)
                end = data.index(b"\0", pos)
                name = prev[:len(prev) - strip] + data[pos:end]
                pos = end + 1
            else:
                end = data.index(b"\0", pos)
                name = data[pos:end]
                pos = start + ((end - start + 8) & ~7)
            prev = name
            paths.add(name.decode("utf-8", errors="replace"))
    except (struct.error, ValueError, IndexError):
        return None
    return paths


def find_git(root: str) -> str | None:
    """git from PATH by absolute path, never from the current directory or the scanned
    repository (Windows would otherwise run a git.exe committed at the repository root)."""
    names = ["git.exe", "git.cmd"] if os.name == "nt" else ["git"]
    cwd = os.path.realpath(os.getcwd())
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or not os.path.isabs(entry) or os.path.realpath(entry) == cwd:
            continue
        for name in names:
            cand = os.path.join(entry, name)
            if os.path.isfile(cand) and os.access(cand, os.X_OK) and not inside(root, cand):
                return cand
    return None


# Settings that would let the repository's own configuration start a program during
# `git log`, overridden on the command line (which takes precedence over every config file).
GIT_SAFE_CONFIG = [
    "core.fsmonitor=false", f"core.hooksPath={os.devnull}", "core.untrackedCache=false",
    "log.showSignature=false", f"gpg.program={os.devnull}", f"gpg.ssh.program={os.devnull}",
    f"gpg.x509.program={os.devnull}", "protocol.allow=never", f"core.sshCommand={os.devnull}",
    f"core.gitProxy={os.devnull}", "credential.helper=", f"core.askPass={os.devnull}",
    f"core.alternateRefsCommand={os.devnull}", "diff.external=", "core.pager=cat",
]


def history_refused(root: str) -> str:
    """Why the history sweep will not run on this repository, or "" when it may."""
    gdir = git_dir(root)
    if gdir is None:
        return "not a git repository"
    config = (read_bytes(os.path.join(gdir, "config"), 1_000_000) or b"").lower()
    if re.search(rb"partialclone|promisor\s*=\s*true", config):
        return "partial clone: reading history could fetch from a remote"
    return ""


def git(root: str, *args: str) -> str | None:
    """Run a read-only git command for the opt-in history sweep. git is found by absolute path
    outside the repository; the environment is stripped of GIT_* variables; lazy fetching,
    network protocols, hooks, fsmonitor, signature programs, pagers and external diff are
    switched off on the command line; text conversion is disabled per command."""
    exe = find_git(root)
    if exe is None:
        return None
    cmd = [exe]
    for item in GIT_SAFE_CONFIG:
        cmd += ["-c", item]
    cmd += ["-C", root, *args]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_PAGER="cat", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_CONFIG_NOSYSTEM="1", GIT_ASKPASS=os.devnull,
               SSH_ASKPASS=os.devnull, GIT_PROTOCOL_FROM_USER="0")
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=120, env=env, check=False,
                             stdin=subprocess.DEVNULL, cwd=os.path.dirname(exe))
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    return res.stdout.decode("utf-8", errors="replace")


def git_ever_committed(root: str, rel: str) -> bool:
    out = git(root, "log", "--all", "--no-show-signature", "--no-textconv", "--no-ext-diff",
              "--format=%h", "-n", "1", "--", rel)
    return bool(out and out.strip())
