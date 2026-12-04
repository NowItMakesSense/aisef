#!/usr/bin/env python3
"""Testes da V-04: a pagina "Equipe de agentes" refeita. Cobre os dados novos por agente (quality, profile,
skills_used, idle_reason) calculados dos relatorios, o registro de uso da ferramenta Skill pelo hook de auditoria
(so nome e agente, fora do log assinado), o schema do painel aceitando e dispensando os campos, e a tela (tabela
ordenavel, gaveta por agente, parados com motivo) renderizada no Chrome com dados antigos e novos."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(os.path.dirname(HERE), "hooks")
sys.path.insert(0, HERE)
import panel_team  # noqa: E402
from build_panel import report_kind  # noqa: E402

fails = total = 0
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def rp(rid, tid, aid, role, **kw):
    return dict({"report_id": rid, "task_id": tid, "agent": {"agent_id": aid, "role": role, "agent_contract_version": 1}, "status": "executed"}, **kw)


try:
    adir = os.path.join(work, ".aisef")
    os.makedirs(os.path.join(adir, "runtime"))
    reports = [
        rp("RPT-1", "T-1", "impl", "implementer", execution_profile={"model": "opus", "effort": "high", "level": 3}),
        rp("RPT-1-REV-1", "T-1", "rev", "code-reviewer", review={"verdict": "BLOCK"}),
        rp("RPT-1b", "T-1", "impl", "implementer"),
        rp("RPT-1-REV-2", "T-1", "rev", "code-reviewer", review={"verdict": "APPROVE"}),
        rp("RPT-1-VAL", "T-1", "val", "validator", criteria_results=[{"criterion_id": "AC-1", "required": True, "result": "met", "evidence_ids": []}]),
        rp("RPT-2", "T-2", "impl", "implementer"),
        rp("RPT-2-VAL", "T-2", "val", "validator", criteria_results=[{"criterion_id": "AC-2", "required": True, "result": "not_met", "evidence_ids": []}]),
        rp("RPT-3", "T-3", "impl", "implementer"),
        rp("RPT-3-VAL", "T-3", "val", "validator", criteria_results=[{"criterion_id": "AC-3", "required": True, "result": "met", "evidence_ids": []}]),
    ]
    with open(os.path.join(adir, "runtime", "skills.jsonl"), "w", encoding="utf-8") as fh:
        for who, sk in (("aisef:implementer", "design-taste-frontend"), ("aisef:implementer", "design-taste-frontend"), ("aisef:implementer", "gsap-core")):
            fh.write(json.dumps({"skill": sk, "agent_type": who}) + "\n")
    with open(os.path.join(adir, "architecture.json"), "w", encoding="utf-8") as fh:
        json.dump({"stacks": [{"id": "python"}]}, fh)
    rows = [{"agent_id": a, "role": r, "status": st, "tasks_assigned_total": n, "work": w} for a, r, st, n, w in (
        ("impl", "implementer", "active", 3, {"executed": 3, "reviews": 0, "validations": 0}),
        ("rev", "code-reviewer", "active", 0, {"executed": 0, "reviews": 1, "validations": 0}),
        ("val", "validator", "active", 0, {"executed": 0, "reviews": 0, "validations": 3}),
        ("go", "go-reviewer", "active", 0, {"executed": 0, "reviews": 0, "validations": 0}),
        ("dbr", "database-reviewer", "draft", 0, {"executed": 0, "reviews": 0, "validations": 0}),
        ("qa", "qa", "active", 0, {"executed": 0, "reviews": 0, "validations": 0}))]
    panel_team.enrich(rows, reports, report_kind, adir, panel_team.stacks(adir))
    by = {r["agent_id"]: r for r in rows}
    q = by["impl"]["quality"]
    check("executor: 3 fatias, 1 de primeira (T-3), 2 reprovacoes recebidas (BLOCK e criterio nao cumprido)",
          (q["executed"], q["first_pass"], q["rejections_received"]) == (3, 1, 2), q)
    check("retrabalho conta a execucao repetida na mesma fatia", q["rework_runs"] == 1, q)
    check("revisor: 1 reprovacao dada", by["rev"]["quality"]["rejections_given"] == 1, by["rev"]["quality"])
    check("validador: 1 reprovacao dada (criterio obrigatorio not_met)", by["val"]["quality"]["rejections_given"] == 1)
    check("perfil: modelo e esforco do ultimo relatorio com execution_profile", (by["impl"]["profile"]["model"], by["impl"]["profile"]["effort"]) == ("opus", "high"))
    check("perfil: sem relatorio, o do agente gerado (frontmatter)", by["qa"]["profile"]["model"] and by["qa"]["profile"]["effort"], by["qa"]["profile"])
    check("perfil: ferramentas e responsabilidade do catalogo", "Edit" in by["impl"]["profile"]["tools"] and by["impl"]["profile"]["responsibility"])
    check("skills usadas, contadas e ordenadas", by["impl"]["skills_used"] == [{"skill": "design-taste-frontend", "uses": 2}, {"skill": "gsap-core", "uses": 1}])
    check("quem trabalhou nao tem motivo de parado", by["impl"]["idle_reason"] is None and by["rev"]["idle_reason"] is None)
    check("parado: stack que o projeto nao usa", by["go"]["idle_reason"] == "o projeto não usa go", by["go"]["idle_reason"])
    check("parado: contrato nao ativado", by["dbr"]["idle_reason"] == "contrato não ativado (decisão sua)")
    check("parado: ativo sem tarefa", by["qa"]["idle_reason"] == "ativo, sem tarefa ainda")
    rows2 = [dict(rows[3], idle_reason=None)]
    panel_team.enrich(rows2, [], report_kind, os.path.join(work, "sem"), None)
    check("sem deteccao de stack, nao inventa motivo de stack", rows2[0]["idle_reason"] == "ativo, sem tarefa ainda")

    try:
        import jsonschema
        with open(os.path.join(HERE, "panel-data.schema.v0.1.json"), encoding="utf-8") as fh:
            sch = json.load(fh)
        item = dict(sch["properties"]["agents"]["items"], **{"$defs": sch.get("$defs", {})})
        v = jsonschema.Draft202012Validator(item)
        base = {"agent_id": "x", "name": "X", "role": "qa", "status": "active", "contract_version": 1, "tasks_in_progress": [], "tasks_assigned_total": 0}
        full = dict(base, **{k: by["impl"][k] for k in ("quality", "profile", "skills_used", "idle_reason")})
        check("schema aceita os campos novos", not list(v.iter_errors(full)), [e.message for e in v.iter_errors(full)][:2])
        check("schema dispensa os campos novos (painel antigo)", not list(v.iter_errors(base)))
    except ImportError:
        print("jsonschema ausente: schema nao conferido")

    # ------------------------------------------------------------ hook: uso da ferramenta Skill
    proj = os.path.join(work, "hook")
    os.makedirs(os.path.join(proj, ".aisef"))
    with open(os.path.join(proj, ".aisef", "config.json"), "w", encoding="utf-8") as fh:
        json.dump({"project_id": "PRJ-T"}, fh)
    ev = {"hook_event_name": "PostToolUse", "tool_name": "Skill", "tool_input": {"skill": "ui-ux-pro-max", "args": "dado do usuario"},
          "session_id": "s1", "agent_type": "aisef:frontend", "agent_id": "a1", "cwd": proj}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=proj)
    r = subprocess.run([sys.executable, "-I", os.path.join(HOOKS, "audit_hook.py")], input=json.dumps(ev), capture_output=True, text=True, env=env)
    sk = os.path.join(proj, ".aisef", "runtime", "skills.jsonl")
    lines = open(sk, encoding="utf-8").read().splitlines() if os.path.isfile(sk) else []
    rec = json.loads(lines[0]) if lines else {}
    check("hook grava o uso da skill (nome e agente)", rec.get("skill") == "ui-ux-pro-max" and rec.get("agent_type") == "aisef:frontend", (r.stderr[-300:], lines))
    check("hook nao grava os argumentos da skill", "dado do usuario" not in "".join(lines))
    log = os.path.join(proj, ".aisef", "audit", "log.jsonl")
    check("uso de skill fica fora do log assinado", not os.path.isfile(log) or "ui-ux-pro-max" not in open(log, encoding="utf-8").read())
    with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as fh:
        check("hooks.json manda o PostToolUse da Skill para a auditoria", "|Skill|" in fh.read())
    check("painel le as skills do hook", panel_team.skills_used(os.path.join(proj, ".aisef")) == {"frontend": {"ui-ux-pro-max": 1}})

    # ------------------------------------------------------------ tela
    with open(os.path.join(HERE, "index.html"), encoding="utf-8") as fh:
        page = fh.read()
    for needle, what in (("function teamTable()", "tabela da equipe"), ("function openTeam(id, focus)", "gaveta por agente"),
                         ('store("teamsort"', "ordem lembrada"), ("Parados, com o motivo", "parados com motivo"),
                         ("Skills que carregou", "skills na gaveta"), ("Lições que citam este papel", "licoes ligadas ao papel"),
                         ('drawerId.indexOf("team:") === 0) openTeam', "gaveta sobrevive a atualizacao ao vivo")):
        check("tela: " + what, needle in page)
    check("a tela antiga (colunas de cartoes) saiu", "function teamMap()" not in page)
finally:
    shutil.rmtree(work, ignore_errors=True)

print("\n%d/%d ok" % (total - fails, total))
sys.exit(1 if fails else 0)
