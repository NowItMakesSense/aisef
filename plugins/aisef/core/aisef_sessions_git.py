#!/usr/bin/env python3
"""AISEF: git e globs das sessoes (estado das worktrees e sobreposicao de areas). Separado de aisef_sessions.py pelo limite de 500 linhas; importe pela aisef_sessions, que reexporta tudo."""
import os
import subprocess
import sys


def _git(wt, *args, timeout=15):
    try:
        r = subprocess.run(["git", "-C", wt] + list(args), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def dirty(wt, paths=None):
    """[(codigo, caminho)] alterados sem commit na worktree (inclui nao rastreados). None se o git falhar."""
    out = _git(wt, "status", "--porcelain=v1", "-uall", *(["--"] + list(paths) if paths else []))
    if out is None:
        return None
    rows = []
    for line in out.splitlines():
        if len(line) > 3:
            p = line[3:].split(" -> ")[-1].strip().strip('"')
            rows.append((line[:2].strip() or "?", p))
    return rows


def worktrees(path):
    """[{path, branch}] de `git worktree list --porcelain` do repositorio que contem `path`."""
    out = _git(path, "worktree", "list", "--porcelain")
    rows, cur = [], None
    for line in (out or "").splitlines():
        if line.startswith("worktree "):
            cur = {"path": os.path.normpath(line[9:].strip()), "branch": None}
            rows.append(cur)
        elif cur is not None and line.startswith("branch "):
            cur["branch"] = line[7:].strip().replace("refs/heads/", "", 1)
    return rows


def _branch(wt):
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import aisef_git
        return aisef_git.current_branch(wt)
    except Exception:
        return None


def _static(pattern):
    """Parte fixa de um glob (ate o primeiro curinga), para comparar areas."""
    cut = min([i for i, c in enumerate(pattern) if c in "*?["] or [len(pattern)])
    return pattern[:cut]


def _norm_glob(p):
    p = str(p or "").replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/") + "/**" if p.endswith("/") else p


def matches(rel, pattern):
    import fnmatch
    pattern = _norm_glob(pattern)
    if not pattern:
        return False
    if fnmatch.fnmatchcase(rel, pattern):
        return True
    if pattern.endswith("/**") and (rel == pattern[:-3] or rel.startswith(pattern[:-2])):
        return True
    return "*" not in pattern and "?" not in pattern and (rel == pattern or rel.startswith(pattern + "/"))


def areas_overlap(a, b):
    """Duas areas (globs) podem cobrir o mesmo arquivo. Aproximado para o lado seguro: na duvida, sobrepoe."""
    a, b = _norm_glob(a), _norm_glob(b)
    if not a or not b:
        return False
    if matches(a, b) or matches(b, a):
        return True
    sa, sb = _static(a), _static(b)
    return sa.startswith(sb) or sb.startswith(sa)
