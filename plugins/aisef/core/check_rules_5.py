#!/usr/bin/env python3

"""AISEF check: grupo de regras do check_project para a verificacao de UI (V-06 e V-07 da 0.18).

V-06: a tarefa de UI declara antes de codar como se comporta (`ui_behavior`: rotas, larguras, overflow, gestos e
estados), e o executor so entrega com a sonda de UI (`ui_probe.py`) anexada ao relatorio e sem achado medium ou pior.
V-07: quem fez nao prova sozinho. O `ui-verifier` roda a sonda de novo (saida propria), testa o que faltou e da o
veredito; sem APPROVE ou WARNING dele a fatia de UI nao fica validada. As capturas tem hash: trocar uma depois do
relatorio e acusado. Tudo vale para tarefa com `ui_behavior`: as antigas recebem so o aviso de que falta declarar."""

import os

from check_project import *  # noqa: F401,F403
from aisef_ui import design_skills, is_ui  # noqa: E402
import ui_probe_io  # noqa: E402

OPEN = {"draft", "ready", "in_progress", "blocked"}
DELIVERED = {"executed", "validated", "completed"}
VERIFIED = {"validated", "completed"}
SEV = {"low": 1, "medium": 2, "high": 3, "critical": 4}
VERIFIER = "ui-verifier"


def find_file(project, ref):
    """A evidencia cita o caminho a partir da raiz do repositorio (.aisef/...) ou da propria pasta .aisef."""
    for base in (os.path.dirname(project), project):
        p = os.path.normpath(os.path.join(base, ref))
        if os.path.isfile(p):
            return p
    return None


def is_verifier(r):
    a = r.get("agent") or {}
    return VERIFIER in (a.get("role"), a.get("agent_id"))


def probe_refs(project, r):
    """Caminhos (resolvidos quando existem) das sondas anexadas a um relatorio."""
    return [find_file(project, e.get("ref", "")) or e.get("ref") for e in r.get("evidence") or [] if e.get("type") == "ui_probe"]


def probe_evidence(project, reports, tid):
    """(relatorio, caminho do report.json da sonda) do ultimo Execution Report do executor que anexou a sonda."""
    found = (None, None)
    for r in reports:
        if r.get("task_id") == tid and not is_verifier(r):
            for p in probe_refs(project, r):
                found = (r, p)
    return found


def rules_ui(_cx):
    """Regras: UI declarada e provada pela sonda (V-06), verificada por outro agente com provas intactas (V-07), e modo de
    design com a skill e a referencia que ele pede (V-02)."""
    project, tasks, reports, rep = _cx.get("project"), _cx.get("tasks") or {}, _cx.get("reports") or [], _cx.get("rep")
    for tid, t in sorted(tasks.items()):
        if not is_ui(t):
            continue
        st = (t.get("state") or {}).get("status")
        where = "tarefa " + tid
        if st in OPEN:
            _modes(rep, where, project, t)
        if not t.get("ui_behavior"):
            if st in OPEN:
                rep.warn("UI-BEHAVIOR-MISSING", where, "tarefa de UI sem ui_behavior: declare rotas, o que muda em cada "
                         "largura, o que fazer quando o conteudo nao cabe, os gestos esperados e os estados, antes de codar")
            continue
        for r in reports:   # provas intactas: hash de cada captura, de quem fez e de quem verificou
            if r.get("task_id") != tid:
                continue
            for p in probe_refs(project, r):
                if p and os.path.isfile(p):
                    probs = ui_probe_io.verify_report(p)
                    if probs:
                        rep.err("UI-EVIDENCE-TAMPERED", where, "prova de UI do relatorio %s nao confere: %s"
                                % (r.get("report_id"), "; ".join(probs[:3])))
        if st not in DELIVERED:
            continue
        r, path = probe_evidence(project, reports, tid)
        _executor_probe(rep, where, tid, t, r, path)
        if st in VERIFIED:
            _verifier(rep, where, tid, t, project, reports, path)


def _modes(rep, where, project, t):
    """V-02: modo que exige referencia sem ela, e modo cuja skill nao esta instalada (aviso: o agente segue sem ela)."""
    for sk in design_skills(t, os.path.dirname(project) if project else None) or []:
        if sk["missing"]:
            rep.warn("DESIGN-MODE-REF-MISSING", where, "modo %s sem ui_design.reference: diga a URL ou a imagem de referencia "
                     "(copia-se estrutura e ritmo, nunca logo, marca, texto ou imagem)" % sk["mode"])
        if not sk["installed"]:
            rep.warn("DESIGN-SKILL-ABSENT", where, "modo %s pede a skill %s, que nao esta instalada: instale pela aisef-tooling "
                     "(%s), decisao do usuario" % (sk["mode"], sk["skill"], sk["source"]))


def _executor_probe(rep, where, tid, t, r, path):
    if not r:
        rep.err("UI-PROBE-MISSING", where, "entregue sem a sonda de UI no relatorio: rode python -I <CORE>/ui_probe.py "
                "run --project . --task %s e anexe o report.json como evidencia do tipo ui_probe" % tid)
        return
    probe = _load(rep, where, r, path)
    if probe is None:
        return
    bad = [f for f in probe.get("findings") or [] if SEV.get(f.get("severity"), 0) >= SEV["medium"]]
    if bad:
        rep.err("UI-PROBE-DIRTY", where, "a sonda anexada tem %d achado(s) medium ou pior (ex.: %s %s em %s px): corrija "
                "ou registre a excecao com motivo em .aisef/ui-probe.ignore.json"
                % (len(bad), bad[0].get("rule"), bad[0].get("selector", ""), bad[0].get("width")))
    names = {x.get("name") for x in probe.get("routes") or []}
    missing = [x["name"] for x in t["ui_behavior"].get("routes") or [] if x.get("name") not in names]
    if missing:
        rep.err("UI-PROBE-MISSING", where, "a sonda anexada nao passou pelas rotas declaradas: %s" % ", ".join(missing))
    gestures = {(i.get("target"), i.get("gesture")) for i in probe.get("interactions") or []}
    undone = [i for i in t["ui_behavior"].get("interactions") or [] if (i["target"], i["gesture"]) not in gestures]
    if undone:
        rep.err("UI-PROBE-MISSING", where, "gesto declarado sem teste na sonda: %s em %s" % (undone[0]["gesture"], undone[0]["target"]))


def _load(rep, where, r, path):
    if not path or not os.path.isfile(path):
        rep.err("UI-PROBE-MISSING", where, "o relatorio %s cita a sonda em %s, que nao existe" % (r.get("report_id"), path))
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as e:
        rep.err("UI-PROBE-MISSING", where, "relatorio da sonda ilegivel (%s): %s" % (path, e))
        return None


def _verifier(rep, where, tid, t, project, reports, exec_path):
    """V-07: a fatia de UI so fica validada com o veredito do ui-verifier, dado com sonda propria."""
    mine = [r for r in reports if r.get("task_id") == tid and is_verifier(r)]
    if not mine:
        rep.err("UI-VERIFY-MISSING", where, "fatia de UI validada sem a verificacao independente: delegue ao agente "
                "ui-verifier (sem contrato ativo? python -I <CORE>/aisef_project.py agents --project . --activate --roles ui-verifier, "
                "decisao do usuario)")
        return
    last = mine[-1]
    executors = {(r.get("agent") or {}).get("agent_id") for r in reports if r.get("task_id") == tid and not is_verifier(r)}
    executors.add((t.get("assigned_agent") or {}).get("agent_id"))
    if (last.get("agent") or {}).get("role") == VERIFIER and (last.get("agent") or {}).get("agent_id") in executors - {VERIFIER}:
        rep.err("UI-VERIFY-SELF", where, "o relatorio %s de verificacao foi feito por quem executou (%s)"
                % (last.get("report_id"), last["agent"]["agent_id"]))
    own = probe_refs(project, last)
    if not own:
        rep.err("UI-VERIFY-MISSING", where, "a verificacao %s nao anexou a sonda dela (evidencia ui_probe em .aisef/reports/ui/%s/verify)"
                % (last.get("report_id"), tid))
    elif exec_path and any(p and os.path.normcase(os.path.abspath(p)) == os.path.normcase(os.path.abspath(exec_path)) for p in own):
        rep.err("UI-VERIFY-SELF", where, "a verificacao %s reaproveitou a sonda do executor: rode a sonda de novo, com saida propria"
                % last.get("report_id"))
    verdict = (last.get("review") or {}).get("verdict")
    if verdict not in ("APPROVE", "WARNING"):
        rep.err("UI-VERIFY-MISSING", where, "o ultimo veredito do ui-verifier (%s) e %s: a fatia de UI nao pode ficar validada"
                % (last.get("report_id"), verdict or "ausente"))


def rules_slop(_cx):
    """Regras: checagem de cara de IA antes do aceite (V-03), so com config.json -> slop_check: on_acceptance."""
    project, rep = _cx.get("project"), _cx.get("rep")
    try:
        with open(os.path.join(project, "config.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError, TypeError):
        return
    if not isinstance(cfg, dict) or cfg.get("slop_check") != "on_acceptance":
        return
    import glob
    stamps = []
    for p in glob.glob(os.path.join(project, "reports", "slop", "SLOP-*.json")):
        try:
            with open(p, encoding="utf-8") as fh:
                stamps.append(parse_time(json.load(fh)["generated_at"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    last = max(stamps) if stamps else None
    by_feature = _cx.get("ev_by_feature") or {}
    for fid, (_, f) in sorted(((_cx.get("by") or {}).get("features") or {}).items()):
        if (f.get("state") or {}).get("status") != "awaiting_acceptance":
            continue
        times = [parse_time(e["timestamp"]) for e in by_feature.get(fid, []) if e.get("timestamp")]
        if last is None or (times and last < max(times)):
            rep.warn("SLOP-REPORT-MISSING", "feature " + fid, "feature aguardando aceite sem checagem de cara de IA depois "
                     "do ultimo trabalho: rode a skill aisef-unslop (python -I <CORE>/slop_report.py --project .) e mostre "
                     "as notas ao usuario junto do aceite")
