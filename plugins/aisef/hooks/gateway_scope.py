#!/usr/bin/env python3
"""AISEF gateway: contexto Git do comando, pedido pendente, escopo autorizado, cd do proprio projeto e aprovacao reforcada. Separado de gateway.py pelo limite de 500 linhas; o gateway reexporta tudo."""
import datetime
import fnmatch
import glob
import json
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I nao poe a pasta do script no path
from gateway_rules import load_json  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.join(os.path.dirname(HERE), "core")


MOVE_RE = re.compile(r"(?:^|[;&|(]\s*)(?:cd|pushd|Set-Location|sl|chdir)\s")


GIT_C_RE = re.compile(r"""\bgit\s+-C\s+("[^"]+"|'[^']+'|[^\s;&|]+)""")


def git_context(cmd, cwd, config, project=None):
    """F-03: branch atual e se ela e de feature. L-02: um unico `cd <pasta> &&` no inicio ou um unico `git -C <pasta>`
    apontando para dentro do projeto (ex.: o worktree da fatia) usa a branch dessa pasta. Qualquer outra mudanca de
    pasta (varios cd, --git-dir, --work-tree, pasta fora do projeto) deixa a branch desconhecida: vale a regra antiga."""
    if "git" not in cmd:
        return None
    sys.path.insert(0, CORE) if CORE not in sys.path else None
    import aisef_git
    g = config.get("git") if isinstance(config.get("git"), dict) else {}
    prefix, base = g.get("branch_prefix") or "feat/", g.get("base_branch") or "main"
    m = CD_PREFIX_RE.match(cmd)
    target = next((x for x in m.groups() if x), None) if m else None
    rest = cmd[m.end():] if m else cmd
    dash_c = {x.strip("\"'") for x in GIT_C_RE.findall(rest)}
    moved = bool(MOVE_RE.search(rest) or re.search(r"--git-dir|--work-tree", cmd) or len(dash_c) > 1 or (target and dash_c))
    target = target or (dash_c.pop() if len(dash_c) == 1 else None)
    branch = None
    if not moved:
        where = cwd
        if target:
            where = os.path.realpath(os.path.join(cwd, target))
            root = os.path.realpath(project or cwd)
            if os.path.normcase(where) != os.path.normcase(root) and \
                    not os.path.normcase(where).startswith(os.path.normcase(root) + os.sep):
                where = None  # pasta fora do projeto: branch desconhecida
        branch = aisef_git.current_branch(where) if where else None
    feature = aisef_git.is_feature_branch(branch, prefix, base) or bool(branch and branch.startswith("slice/"))
    return {"branch": branch, "feature": feature, "prefix": prefix, "base": base, "push_targets": [], "aisef_git": aisef_git}


def is_pending_request(tool, path, inp):
    """Propor um pedido ao Approval Center (Write de um pedido novo e pendente) nao e decidir."""
    if tool != "Write" or not re.search(r"(?:^|/)\.aisef/approvals/[^/]+\.json$", path) or os.path.exists(path):
        return False
    try:
        doc = json.loads(inp.get("content") or "")
    except ValueError:
        return False
    return isinstance(doc, dict) and doc.get("status") == "pending" and "decision" not in doc and "resulting_ref" not in doc


def scope_covers(project, resource, env, now, max_days=None, branches=None):
    """Autorizacao de escopo ativa que cobre o recurso. Para git_feature_branch (F-03), as branches do push precisam
    casar com resource_filters.branches; sem o filtro, nao cobre."""
    if resource == "git_feature_branch" and not branches:
        return None
    for path in glob.glob(os.path.join(project, ".aisef", "authorizations", "*.json")):
        try:
            a = load_json(path)
        except (OSError, ValueError):
            continue
        if a.get("kind") != "scope" or a.get("status") != "active" or a.get("environment") != env:
            continue
        if resource not in a.get("resources", []):
            continue
        if resource == "git_feature_branch":
            pats = (a.get("resource_filters") or {}).get("branches") or []
            if not pats or not all(any(fnmatch.fnmatchcase(b, p) for p in pats) for b in branches):
                continue
        v = a.get("validity", {})
        try:
            start = datetime.datetime.fromisoformat(v["valid_from"])
            end = datetime.datetime.fromisoformat(v["valid_until"])
        except (KeyError, ValueError):
            continue
        if max_days is not None and (end - start).total_seconds() > max_days * 86400:
            continue  # escopo acima do teto da politica (7 dias) nao vale
        if start <= now <= end:
            return a.get("authorization_id", os.path.basename(path))
    return None


CD_PREFIX_RE = re.compile(r"""^\s*cd\s+(?:"([^"]*)"|'([^']*)'|([^\s;&|]+))\s*(?:&&|;)\s*""")


def _same_dir(path, project, cwd=None):
    """`path` (de um `cd`) aponta para a raiz do projeto? Aceita caminho relativo ao cwd e o estilo Git Bash (/c/...)."""
    m = re.match(r"^/([a-zA-Z])(/.*)?$", path)
    if os.name == "nt" and m:
        path = m.group(1) + ":" + (m.group(2) or "/")
    if not os.path.isabs(path):
        path = os.path.join(cwd or project, path)

    def canon(p):
        return os.path.normcase(os.path.normpath(os.path.abspath(p)))
    return canon(path) == canon(project)


def strip_project_cd(cmd, project, cwd=None):
    """Remove prefixos `cd <raiz do projeto> &&` e `cd <raiz do projeto>;` antes de comparar com a operacao exata
    aprovada. Um `cd` para outro diretorio fica no comando: ali a operacao seria outra."""
    while True:
        m = CD_PREFIX_RE.match(cmd)
        if not m:
            break
        target = next(g for g in m.groups() if g is not None)
        if not _same_dir(target, project, cwd):
            break
        cmd = cmd[m.end():]
    return cmd.strip()


def reinforced_for(project, operation, now, cwd=None):
    operation = strip_project_cd(operation, project, cwd)
    for path in glob.glob(os.path.join(project, ".aisef", "authorizations", "*.json")):
        try:
            a = load_json(path)
        except (OSError, ValueError):
            continue
        if a.get("kind") != "reinforced" or a.get("status") != "approved" or a.get("consumed"):
            continue
        if strip_project_cd(a.get("operation") or "", project, cwd) != operation:
            continue
        try:
            if now <= datetime.datetime.fromisoformat(a["expires_at"]):
                return a.get("approval_id", os.path.basename(path))
        except (KeyError, ValueError):
            continue
    return None
