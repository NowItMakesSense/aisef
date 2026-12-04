#!/usr/bin/env python3

"""AISEF check: grupo de regras do check_project para a verificacao de UI (V-06 e V-07 da 0.18).

V-06: a tarefa de UI declara antes de codar como se comporta (`ui_behavior`: rotas, larguras, overflow, gestos e
estados), e o executor so entrega com a sonda de UI (`ui_probe.py`) anexada ao relatorio e sem achado medium ou pior.
V-07: quem fez nao prova sozinho. O `ui-verifier` roda a sonda de novo (saida propria), testa o que faltou e da o
veredito; sem APPROVE ou WARNING dele a fatia de UI nao fica validada. As capturas tem hash: trocar uma depois do
relatorio e acusado. Tudo vale para tarefa com `ui_behavior`: as antigas recebem so o aviso de que falta declarar."""

import os

from check_project import *  # noqa: F401,F403
from aisef_ui import design_skills, is_ui, recipe_gaps  # noqa: E402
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
            if t.get("ui_gates") and st in DELIVERED - {"completed"}:   # R-13 (0.20): tarefa nova nao escapa dos portoes
                rep.err("UI-BEHAVIOR-MISSING", where, "tarefa de UI entregue sem ui_behavior: sem ela nao ha sonda, critico nem "
                        "previa. Declare rotas, larguras, overflow, gestos e estados e refaca a prova")
            elif st in OPEN:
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
        _recipe(rep, where, t, [x for x in reports if x.get("task_id") == tid and not is_verifier(x)])
        _preview(rep, where, tid, st, project)
        _sketch(rep, where, tid, t, st, project)
        if st != "completed":
            _duplicates(rep, where, tid, project)
        if st in VERIFIED:
            _verifier(rep, where, tid, t, project, reports, path)


def _recipe(rep, where, t, mine):
    """P-02: fase da receita fora do relatorio, ou pulada sem motivo (aviso). So para relatorio que registra a receita
    (ui_recipe) ou fatia com modo declarado: relatorios de antes da 0.19 nao tem o campo."""
    if not mine or not (mine[-1].get("ui_recipe") or (t.get("ui_design") or {}).get("modes")):
        return
    gaps = recipe_gaps(t, mine[-1])
    if gaps:
        rep.warn("UI-RECIPE-SKIPPED", where, "receita de UI incompleta no relatorio %s: %s" % (mine[-1].get("report_id"), "; ".join(gaps)))


def _duplicates(rep, where, tid, project):
    """R-14 (0.20): arquivo novo da fatia com o nome de um componente que ja existe em outro arquivo (aviso)."""
    import ui_consistency
    import ui_preview
    repo = os.path.dirname(project)
    man = ui_preview._load(os.path.join(ui_preview.ui_dir(repo, tid), "preview", "manifest.json"), {}) or {}
    for new, old in ui_consistency.duplicates(repo, [f["path"] for f in man.get("changed") or [] if f.get("new")]):
        rep.warn("DESIGN-COMPONENT-DUPLICATE", where, "%s parece duplicar %s: reuse o componente que ja existe (inventario em "
                 "tokens.components)" % (new, old))


def _sketch(rep, where, tid, t, st, project):
    """R-06 (0.20): fatia page ou recreate so e entregue com o esboco escolhido pelo usuario, ou dispensado com motivo."""
    ud = t.get("ui_design") or {}
    if st == "completed" or not ({"page", "recreate"} & set(ud.get("modes") or [])):
        return
    if ud.get("sketch") == "skip":
        if not (ud.get("sketch_skip_reason") or "").strip():
            rep.err("UI-SKETCH-MISSING", where, "esboco dispensado sem motivo (ui_design.sketch_skip_reason)")
        return
    import ui_moodboard
    if not ui_moodboard.decision(os.path.dirname(project), tid):
        rep.err("UI-SKETCH-MISSING", where, "fatia %s entregue sem esboco escolhido pelo usuario: variantes em "
                ".aisef/reports/ui/%s/sketch/variants/ e python -I <CORE>/ui_moodboard.py request --project . --task %s"
                % ("/".join(sorted({"page", "recreate"} & set(ud["modes"]))), tid, tid))


def _preview(rep, where, tid, st, project):
    """P-04: fatia de UI entregue com a previa; validada so com a previa aprovada pelo usuario e intacta. Fatia ja
    concluida (completed) sem previa nenhuma e de antes da 0.19: nao e cobrada."""
    import ui_preview
    repo = os.path.dirname(project)
    sha = ui_preview.manifest_sha(repo, tid)
    if sha is None:
        if st != "completed":
            rep.err("UI-PREVIEW-MISSING", where, "fatia de UI entregue sem a previa para o usuario: rode python -I <CORE>/ui_preview.py "
                    "build --project . --task %s e abra o pedido (ui_preview.py request)" % tid)
        return
    if st not in VERIFIED:
        return
    crit = ui_preview.critique(repo, tid)   # R-10 (0.20): a estetica foi julgada antes de o usuario ver
    if not crit or crit.get("verdict") not in ("APPROVE", "WARNING"):
        rep.err("UI-CRITIQUE-MISSING", where, "fatia de UI validada sem o parecer do design-critic com APPROVE ou WARNING "
                "(.aisef/reports/ui/%s/critique.json: %s)" % (tid, (crit or {}).get("verdict") or "ausente"))
    req = ui_preview.latest_request(project, tid)
    if not req or req.get("status") != "approved":
        rep.err("UI-PREVIEW-UNAPPROVED", where, "fatia de UI validada sem a aprovacao da previa pelo usuario (%s)"
                % ("pedido %s esta %s" % (req["request_id"], req.get("status")) if req else "nenhum pedido ui_preview"))
        return
    if (req.get("ui_preview") or {}).get("manifest_sha256") != sha:
        rep.err("UI-PREVIEW-UNAPPROVED", where, "a previa aprovada (%s) nao e a atual: a previa foi refeita depois" % req["request_id"])
        return
    probs = ui_preview.verify(repo, tid)
    if probs:
        rep.err("UI-PREVIEW-UNAPPROVED", where, "aprovada, mas mudou depois: %s" % "; ".join(probs[:3]))


def _modes(rep, where, project, t):
    """V-02: modo que exige referencia sem ela, e modo cuja skill nao esta instalada (aviso: o agente segue sem ela)."""
    for sk in design_skills(t, os.path.dirname(project) if project else None) or []:
        if sk["missing"]:
            rep.warn("DESIGN-MODE-REF-MISSING", where, "modo %s sem ui_design.reference: diga a URL ou a imagem de referencia "
                     "(copia-se estrutura e ritmo, nunca logo, marca, texto ou imagem)" % sk["mode"])
        if sk["mode"] == "page" and not sk["reference"] and not (t.get("ui_design") or {}).get("reference") and project:
            import ui_reference   # R-05 (0.20): tela sem referencia propria usa as do projeto; sem nenhuma, avisa
            if not ui_reference.load(os.path.dirname(project))["references"]:
                rep.warn("DESIGN-PAGE-REF-MISSING", where, "fatia page sem referencia visual (nem da tela, em ui_design.reference, "
                         "nem do projeto, em .aisef/design/references): pergunte ao usuario no ramo interface do Grill")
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
    # R-15 (0.20): com autoridade de design, a checagem de cara de IA no aceite e o padrao (slop_check: "off" desliga)
    default = "on_acceptance" if os.path.isfile(os.path.join(project, "design", "tokens.json")) else None
    if not isinstance(cfg, dict) or cfg.get("slop_check", default) != "on_acceptance":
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
