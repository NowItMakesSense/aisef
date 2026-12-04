#!/usr/bin/env python3
"""AISEF painel, Equipe de agentes (V-04): se cada agente trabalhou bem, com que trabalha e por que esta parado.

Dados opcionais das linhas de `agents` no panel-data (o painel antigo continua abrindo sem eles):
- quality: fatias executadas aprovadas de primeira, reprovacoes recebidas (revisor ou validador deu BLOCK, ou o
  relatorio falhou) e dadas (quando o agente e revisor ou validador), e o retrabalho (execucoes repetidas na mesma
  fatia);
- profile: modelo e esforco (o ultimo `execution_profile` dos relatorios; sem ele, o do agente gerado), ferramentas,
  ativacao e responsabilidade do catalogo;
- skills_used: skills que o agente carregou pela ferramenta Skill (.aisef/runtime/skills.jsonl, gravado pelo hook);
- idle_reason: por que nao trabalhou (contrato nao ativado, stack que o projeto nao tem, ativo sem tarefa).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTS_MD = os.path.join(os.path.dirname(HERE), "agents")
CATALOG = os.path.join(HERE, "agents", "catalog.v0.1.json")


def _catalog():
    try:
        with open(CATALOG, encoding="utf-8") as fh:
            return {r["id"]: r for r in json.load(fh)["roles"]}
    except (OSError, ValueError, KeyError):
        return {}


def _frontmatter(role):
    """model e effort do agente gerado (plugins/aisef/agents/<papel>.md)."""
    try:
        with open(os.path.join(AGENTS_MD, role + ".md"), encoding="utf-8") as fh:
            head = fh.read(2000).split("---")[1]
    except (OSError, IndexError):
        return {}
    return {k: v.strip() for k, v in re.findall(r"^(model|effort):\s*(\S+)", head, re.M)}


def _rejected(rp):
    """Revisor deu BLOCK, validador achou criterio obrigatorio nao cumprido, ou a execucao falhou."""
    return ((rp.get("review") or {}).get("verdict") == "BLOCK") or rp.get("status") in ("failed", "blocked") or any(
        c.get("required") and c.get("result") == "not_met" for c in rp.get("criteria_results") or [])


def stacks(aisef_dir):
    """Stacks detectadas (.aisef/architecture.json); None quando a deteccao nao rodou (sem motivo de stack)."""
    try:
        with open(os.path.join(aisef_dir, "architecture.json"), encoding="utf-8") as fh:
            arch = json.load(fh)
    except (OSError, ValueError):
        return None
    return [x.get("id") for x in arch.get("stacks") or [] if isinstance(x, dict)]


def skills_used(aisef_dir):
    """{agent_type sem o prefixo 'aisef:': {skill: usos}}."""
    out = {}
    try:
        with open(os.path.join(aisef_dir, "runtime", "skills.jsonl"), encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError:
        return out
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        who = str(r.get("agent_type") or "orchestrator").split(":")[-1]
        if r.get("skill"):
            d = out.setdefault(who, {})
            d[r["skill"]] = d.get(r["skill"], 0) + 1
    return out


def enrich(rows, reports, report_kind, aisef_dir, stacks=None):
    """Acrescenta quality, profile, skills_used e idle_reason a cada linha de agente (in place)."""
    cat, used = _catalog(), skills_used(aisef_dir)
    by_task = {}
    for rp in reports:
        if rp.get("task_id"):
            by_task.setdefault(rp["task_id"], []).append(rp)
    for row in rows:
        aid, role = row["agent_id"], row["role"]
        mine = [rp for rp in reports if (rp.get("agent") or {}).get("agent_id") == aid]
        executed = sorted({rp["task_id"] for rp in mine if rp.get("task_id") and report_kind(rp) == "execution"})
        received, first, rework = 0, 0, 0
        for tid in executed:
            others = [rp for rp in by_task.get(tid, []) if report_kind(rp) != "execution" or _rejected(rp)]
            bad = sum(1 for rp in others if _rejected(rp))
            received += bad
            first += not bad
            runs = sum(1 for rp in by_task.get(tid, []) if report_kind(rp) == "execution" and (rp.get("agent") or {}).get("agent_id") == aid)
            rework += max(0, runs - 1)
        given = sum(1 for rp in mine if report_kind(rp) != "execution" and _rejected(rp))
        row["quality"] = {"first_pass": first, "executed": len(executed), "rejections_received": received,
                          "rejections_given": given, "rework_runs": rework}
        prof = next((rp.get("execution_profile") for rp in reversed(mine) if rp.get("execution_profile")), None) or {}
        fm, c = _frontmatter(role), cat.get(role, {})
        row["profile"] = {"model": prof.get("model") or fm.get("model"), "effort": prof.get("effort") or fm.get("effort"),
                          "tools": c.get("tools", []), "activation": c.get("activation"), "tier": c.get("tier", "core"),
                          "group": c.get("group"), "kind": c.get("kind"),
                          "responsibility": (c.get("responsibilities") or [None])[0]}
        row["skills_used"] = [{"skill": k, "uses": v} for k, v in sorted((used.get(role) or {}).items(), key=lambda kv: -kv[1])]
        row["idle_reason"] = _idle(row, c, stacks)
    return rows


def _idle(row, c, stacks):
    w = row.get("work") or {}
    if any(w.get(k) for k in ("executed", "reviews", "validations")) or row.get("tasks_assigned_total"):
        return None
    act = str(c.get("activation") or "")
    if act.startswith("stack:") and stacks is not None:
        need = act[6:].split("|")
        if not set(need) & set(stacks):
            return "o projeto não usa %s" % " nem ".join(need)
    if row.get("status") != "active":
        return "contrato não ativado (decisão sua)"
    return "ativo, sem tarefa ainda"
