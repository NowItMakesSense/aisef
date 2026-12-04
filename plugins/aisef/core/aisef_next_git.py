#!/usr/bin/env python3
"""AISEF next: estado do Git, branch da feature, worktree da fatia e comandos de integracao. Separado de aisef_next.py pelo limite de 500 linhas; o aisef_next reexporta tudo."""
import os
import re
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aisef_project as ap  # noqa: E402


def feature_branch(feature_id, prefix="feat/"):
    """FEAT-LOGIN -> feat/login (id sem o prefixo FEAT-, minusculas, so [a-z0-9-])."""
    slug = re.sub(r"^feat[-_]", "", feature_id.strip(), flags=re.I).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-") or "feature"
    return prefix + slug


def git_state(project, remote="origin"):
    """Branch atual, branches locais, a URL do remote e se ja ha commit (somente leitura, sem rede).
    Fora de um repositorio: {current: None, branches: None, remote_url: None, has_head: False}."""
    def run(*args):
        try:
            r = subprocess.run(["git", "-C", project] + list(args), capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            return None
        return r.stdout if r.returncode == 0 else None
    has_head = True
    cur = run("rev-parse", "--abbrev-ref", "HEAD")
    if cur is None:
        if run("rev-parse", "--git-dir") is None:
            return {"current": None, "branches": None, "remote_url": None, "has_head": False}
        # repositorio sem nenhum commit ainda: o rev-parse falha, mas o HEAD simbolico ja diz a branch
        has_head = False
        cur = run("symbolic-ref", "--short", "HEAD") or "HEAD"
    heads = run("for-each-ref", "--format=%(refname:short)", "refs/heads")
    url = run("remote", "get-url", remote)
    return {"current": cur.strip(), "branches": set((heads or "").split()), "remote_url": url.strip() if url else None,
            "has_head": has_head}


def commit_setup(gs):
    """Acao first_commit quando o repositorio existe mas nao tem nenhum commit: sem ponto fixo, o diff de cada tarefa
    mistura o projeto inteiro e revisao por diff (code-review, PR) nao tem base. O commit inicial e o que mais leva
    segredo (.env, chave), entao a varredura de segredos roda no index antes dele. So aviso; o commit pede aprovacao."""
    if not gs or gs.get("current") is None or gs.get("has_head") is not False:
        return None  # sem repositorio (setup_remote cuida), git_state antigo sem a chave, ou ja ha commit
    return {"kind": "first_commit", "branch": gs["current"],
            "commands": ["git add -A",
                         "python -I %s --project . --only secrets,diff"
                         % os.path.join(HERE, "aisef_verify.py").replace("\\", "/"),
                         "git commit -m \"chore: estado inicial\""],
            "approval": "git_operation commit",
            "hint": "o repositorio nao tem nenhum commit: nao ha ponto fixo para o diff das tarefas, code-review nem "
                    "PR. Leve ao usuario o commit inicial (aisef-approve) antes de executar a primeira feature; rode a "
                    "varredura de segredos no index antes de commitar e, se reprovar, tire o arquivo (git rm --cached, "
                    ".gitignore) em vez de commitar"}


def remote_setup(project, gitcfg, gs):
    """Acao setup_remote quando o projeto nao tem repositorio Git ou nao tem o remote: antes do primeiro push,
    conferir se o repositorio ja existe no GitHub e ligar ou criar (decisao do usuario; o gateway pergunta)."""
    if gs is None or "remote_url" not in gs or (gs.get("current") is not None and gs.get("remote_url")):
        return None  # sem leitura do remote (git_state antigo ou passado sem a chave), ou tudo certo
    remote, base = gitcfg["remote"], gitcfg["base_branch"]
    name = os.path.basename(os.path.abspath(project)) or "projeto"
    act = {"kind": "setup_remote", "status": "no_git" if gs.get("current") is None else "no_remote",
           "remote": remote, "repo_name": name,
           "check": "gh repo view %s --json nameWithOwner,url" % name,
           "if_exists": "git remote add %s <url devolvida pelo gh repo view>" % remote,
           "if_missing": "gh repo create %s --private --source . --remote %s" % (name, remote),
           "hint": "antes do primeiro push: pergunte ao usuario se o projeto ja tem repositorio no GitHub (com outro "
                   "nome ou dono, use o dele) e rode o check; ligar ou criar o repositorio e decisao dele"}
    if act["status"] == "no_git":
        act["init"] = "git init -b %s" % base
        act["hint"] = "o projeto nao e um repositorio Git: crie com o init antes da primeira feature; depois, " + act["hint"]
    return act


def slice_worktree_info(project, feature_id, task_id, gitcfg):
    """L-02: onde a fatia roda e como criar o worktree (a partir da branch da feature, se ela existir)."""
    path, branch = ap.slice_worktree(task_id), ap.slice_branch(feature_id, task_id)
    exists = os.path.isdir(os.path.join(project, path))
    base = (gitcfg.get("branch_prefix") or "feat/") + (feature_id or "").lower().replace("feat-", "")
    return {"path": path, "branch": branch, "exists": exists, "feature_branch": base,
            "create_cmd": None if exists else "git worktree add %s -b %s" % (path, branch),
            "sync_cmd": "git -C %s merge %s" % (path, base)}


def integrate_cmds(feature_id, task_id):
    """L-02: integrar a fatia na branch da feature, rodado na raiz do projeto (na branch da feature)."""
    path, branch = ap.slice_worktree(task_id), ap.slice_branch(feature_id, task_id)
    return {"commands": ["git merge --no-ff %s -m \"integra %s\"" % (branch, task_id),
                         "git worktree remove %s" % path, "git branch -d %s" % branch],
            "on_conflict": ("git merge --abort e registre: aisef_project.py append --type task_rejected --task %s "
                            "--data '{\"merge_conflict\": true}' --summary \"%s: conflito ao integrar\"; a nova tentativa "
                            "traz a branch da feature para o worktree (sync_cmd) e resolve la" % (task_id, task_id))}
