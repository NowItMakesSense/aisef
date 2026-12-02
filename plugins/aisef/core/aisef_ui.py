#!/usr/bin/env python3
"""AISEF: criterios das tarefas de UI (autoridade de design e, desde a V-06, sonda num navegador real).

Chamado pelo `aisef_new.py feature` para cada tarefa do brief que toca UI."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aisef_project as ap  # noqa: E402


# Exemplo de `ui_behavior` (V-06) para o `aisef_new.py example feature`: tela de nova senha.
EXAMPLE = {"base_url": "http://127.0.0.1:5173", "routes": [{"name": "nova-senha", "path": "/reset?token=exemplo", "wait_for": "form"}],
           "widths": {"<=480": "formulario em uma coluna, botao com largura total", ">=481": "cartao centralizado de ate 420 px"},
           "overflow": [{"target": ".regras-senha", "strategy": "wrap"}],
           "interactions": [{"target": ".mostrar-senha", "gesture": "click", "expect": "change"}],
           "states": ["loading", "error"]}


def is_ui(t):
    """Tarefa do brief (touches/role) ou contrato (touches/assigned_agent) que toca a interface."""
    role = t.get("role") or (t.get("assigned_agent") or {}).get("role")
    return "ui" in (t.get("touches") or []) or role == "frontend"


def add_criteria(project, tasks):
    """Acrescenta os criterios de UI ao brief: tokens de design (quando ha autoridade) e a sonda (quando ha ui_behavior)."""
    tokens = os.path.isfile(os.path.join(ap.aisef_dir(project), "design", "tokens.json"))
    for t in [t for t in tasks if is_ui(t)]:
        if tokens:
            t["criteria"].setdefault("AC-%s-DESIGN" % t["id"], {
                "text": "UI sem cores nem fontes fora da autoridade de design (.aisef/design/tokens.json)",
                "command": "python -I <CORE>/design_check.py scan --project . --task %s" % t["id"]})
        if t.get("ui_behavior"):  # V-06: UI declarada vira criterio provado pela sonda num navegador real
            t["criteria"].setdefault("AC-%s-UIPROBE" % t["id"], {
                "text": "UI provada pela sonda nas rotas e gestos declarados (5 larguras, toque e teclado), sem achado medium ou pior",
                "command": "python -I <CORE>/ui_probe.py run --project . --task %s" % t["id"]})
    if any(t.get("ui_behavior") for t in tasks if is_ui(t)):
        ensure_verifier(project)


def ensure_verifier(project):
    """V-07: a primeira fatia de UI declarada cria o rascunho do Agent Contract do ui-verifier (tier extended: um
    projeto so de backend nao o carrega). Ativar e decisao do usuario; sem ele ativo, o despacho o aponta como inativo
    e o aisef-check recusa a fatia validada sem a verificacao (UI-VERIFY-MISSING)."""
    import aisef_agents
    path = os.path.join(ap.aisef_dir(project), "contracts", "agents", "ui-verifier.json")
    if not os.path.exists(path):
        aisef_agents.write_agent_drafts(project, ["ui-verifier"])
    with open(path, encoding="utf-8") as fh:
        active = (json.load(fh) or {}).get("status") == "active"
    if not active:
        print("fatia de UI declarada: o agente ui-verifier verifica cada entrega num navegador real. Ative o contrato "
              "(decisao sua): python -I <CORE>/aisef_project.py agents --project . --activate --roles ui-verifier")
    return active



# ---------------------------------------------------------------------------- V-02: modos de design -> skills
MODES_FILE = os.path.join(HERE, "design-skills.v0.1.json")


def design_modes():
    with open(MODES_FILE, encoding="utf-8") as fh:
        return json.load(fh)["modes"]


def skill_installed(name, project=None):
    """A skill esta onde o Claude Code a carrega? Pasta do projeto, do usuario ou de um plugin instalado (cache)."""
    home = os.path.join(os.path.expanduser("~"), ".claude")
    roots = [os.path.join(project, ".claude", "skills")] if project else []
    roots.append(os.path.join(home, "skills"))
    if any(os.path.isfile(os.path.join(r, name, "SKILL.md")) for r in roots):
        return True
    cache = os.path.join(home, "plugins")
    if os.path.isdir(cache):
        for dirpath, dirs, _ in os.walk(cache):
            if os.path.basename(dirpath) == "skills" and name in dirs and os.path.isfile(os.path.join(dirpath, name, "SKILL.md")):
                return True
            if dirpath.count(os.sep) - cache.count(os.sep) > 7:
                dirs[:] = []
    return False


def design_skills(task, project=None, installed=None):
    """Skills dos modos declarados em ui_design.modes: so as do modo (nunca o texto da skill: o agente a carrega pela
    ferramenta Skill), com o uso em poucas linhas, a evidencia e o que falta (skill ausente, referencia ausente).
    Sem modo declarado devolve None: o pacote fica como antes da 0.18."""
    ud = task.get("ui_design") or {}
    modes = ud.get("modes") or []
    if not modes:
        return None
    cat, out = design_modes(), []
    check = installed or (lambda n: skill_installed(n, project))
    for m in modes:
        d = cat.get(m)
        if not d:
            continue
        missing = [r for r in d.get("requires", []) if not ud.get(r)]
        out.append({"mode": m, "skill": d["skill"], "installed": bool(check(d["skill"])), "source": d["source"],
                    "support": d.get("support", []), "use": d["use"], "evidence": d["evidence"],
                    "reference": ud.get("reference") if "reference" in d.get("requires", []) else None,
                    "missing": missing})
    return out
