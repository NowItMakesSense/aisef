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


def refuse_quick(paths):
    """R-13 (0.20): mudanca em arquivo de interface nao vai pelo caminho rapido (sem sonda, critico nem previa)."""
    import aisef_triage
    ui = aisef_triage.ui_paths(paths or [])
    if ui:
        raise SystemExit("nada foi criado; %s e interface: use a triagem (aisef_triage.py), que da lean com fatia de UI "
                         "(sonda, critico de design e previa para voce aprovar)" % ", ".join(ui[:3]))


def add_criteria(project, tasks):
    """Acrescenta os criterios de UI ao brief: tokens de design (quando ha autoridade) e a sonda (quando ha ui_behavior).
    R-13 (0.20): marca a tarefa de UI com ui_gates 0.20, que liga as regras duras (UI-BEHAVIOR-MISSING como erro)."""
    tokens = os.path.isfile(os.path.join(ap.aisef_dir(project), "design", "tokens.json"))
    for t in [t for t in tasks if is_ui(t)]:
        t.setdefault("ui_gates", "0.20")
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
    crit = os.path.join(ap.aisef_dir(project), "contracts", "agents", "design-critic.json")
    if not os.path.exists(crit):   # R-10 (0.20): o critico de design acompanha o verificador
        aisef_agents.write_agent_drafts(project, ["design-critic"])
    with open(path, encoding="utf-8") as fh:
        active = (json.load(fh) or {}).get("status") == "active"
    if not active:
        print("fatia de UI declarada: o agente ui-verifier verifica cada entrega num navegador real. Ative o contrato "
              "(decisao sua): python -I <CORE>/aisef_project.py agents --project . --activate --roles ui-verifier")
    return active



# ---------------------------------------------------------------------------- V-02: modos de design -> skills
MODES_FILE = os.path.join(HERE, "design-skills.v0.2.json")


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


# ---------------------------------------------------------------------------- P-02: receita por fase
def catalog():
    with open(MODES_FILE, encoding="utf-8") as fh:
        return json.load(fh)


def recipe_for(task, project=None, installed=None):
    """Receita da fatia de UI: as fases dos modos declarados, mescladas na ordem do catalogo, sem fase repetida (a
    fase que aparece em dois modos junta as regras e as skills). Fatia de UI sem modo recebe a receita minima. Skill
    ausente nao trava: a fase sai `skipped_skill` e segue com a regra minima (D2). Nunca traz o texto da skill."""
    if not is_ui(task):
        return None
    cat = catalog()
    modes = [m for m in ((task.get("ui_design") or {}).get("modes") or []) if m in cat["modes"]]
    sources = [(m, cat["modes"][m]["recipe"]) for m in modes] or [(None, cat["minimal_recipe"])]
    check = installed or (lambda n: skill_installed(n, project))
    tid = task.get("task_id") or "<T>"
    merged = {}
    for mode, recipe in sources:
        for ph in recipe:
            cur = merged.setdefault(ph["phase"], {"phase": ph["phase"], "modes": [], "steps": [], "optional": True})
            cur["modes"].append(mode)
            cur["optional"] = cur["optional"] and bool(ph.get("optional"))
            step = {k: (v.replace("<T>", tid) if isinstance(v, str) else v) for k, v in ph.items() if k not in ("phase", "optional")}
            if step["skill"]:
                step["installed"] = bool(check(step["skill"]))
                if not step["installed"]:
                    step["skipped_skill"] = "skill %s ausente: siga a regra minima" % step["skill"]
            if step not in cur["steps"]:
                cur["steps"].append(step)
    return [merged[p] for p in cat["phases"] if p in merged]


def precedence():
    return catalog()["precedence"]


def recipe_gaps(task, report):
    """UI-RECIPE-SKIPPED: fases obrigatorias da receita que o Execution Report nao registrou, ou pulou sem motivo."""
    rec = recipe_for(task, installed=lambda _n: True)
    if not rec:
        return []
    done = {r.get("phase"): r for r in (report.get("ui_recipe") or []) if isinstance(r, dict)}
    out = []
    for ph in rec:
        if ph["optional"]:
            continue
        got = done.get(ph["phase"])
        if not got:
            out.append("%s: fase nao registrada" % ph["phase"])
        elif got.get("status") == "skipped" and not (got.get("reason") or "").strip():
            out.append("%s: pulada sem motivo" % ph["phase"])
    return out


# ---------------------------------------------------------------------------- P-06: sugestao de modo
_HINTS = [("recreate", ("recriar", "recria", "copiar o design", "igual ao site", "referencia")),
          ("3d", ("3d", "three.js", "threejs", "modelo 3")),
          ("motion", ("animacao", "animação", "animar", "transicao", "transição", "ao rolar", "parallax")),
          ("page", ("tela", "pagina", "página", "painel", "dashboard", "layout")),
          ("component", ("botao", "botão", "tabela", "formulario", "formulário", "card", "componente", "modal", "campo"))]


def suggest_modes(task):
    """Modos sugeridos para a fatia, com motivo e confianca. Sempre confirmados pelo usuario (D5): confianca baixa vira
    pergunta. Fatia que nao toca UI nao recebe sugestao."""
    if not is_ui(task):
        return None
    text = " ".join(str(task.get(k) or "") for k in ("title", "objective")).lower()
    files = " ".join(task.get("files") or task.get("scope", {}).get("files_allowed") or []).lower()
    ref = (task.get("ui_design") or {}).get("reference")
    modes, why = [], []
    for mode, words in _HINTS:
        hit = [w for w in words if w in text]
        if mode == "recreate" and ref:
            hit.append("referencia anexada")
        if mode == "3d" and any(x in files for x in ("three", ".glb", ".gltf")):
            hit.append("arquivo 3D")
        if hit:
            modes.append(mode)
            why.append("%s: %s" % (mode, ", ".join(hit)))
    # palavras de outro dominio no titulo (seguranca, auth, migracao) com cara de UI: provavel engano, pergunte
    other = [w for w in ("seguranca", "segurança", "auth", "token", "senha", "csrf", "migracao", "migração", "permissao", "permissão") if w in text]
    confidence = "high" if len(modes) == 1 and not other else "medium" if modes and not other else "low"
    return {"modes": modes, "reason": "; ".join(why) or "nada no titulo ou objetivo indica o tipo de trabalho",
            "confidence": confidence,
            "ask": confidence == "low" and "Que tipo de trabalho de interface e esta fatia (component, page, recreate, motion, 3d)? %s"
            % ("Vi termos de %s, que nao sao de interface." % ", ".join(other) if other else "")}
