#!/usr/bin/env python3
"""Testes da V-07: o ui-verifier confere toda entrega de UI com provas, e sem o veredito dele a fatia nao fica validada.
Cobre o catalogo e o agente gerado, a escolha de revisores, as regras UI-VERIFY-MISSING, UI-VERIFY-SELF e
UI-EVIDENCE-TAMPERED, a prancha de provas (ui_board.py) e o link dela no painel."""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["AISEF_HOME"] = os.path.join(work, "home")
import aisef_catalog  # noqa: E402
import aisef_new  # noqa: E402
import aisef_project as ap  # noqa: E402
import aisef_review  # noqa: E402
import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402
import ui_board  # noqa: E402
import ui_probe_io  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def path(*p):
    return os.path.join(proj, ".aisef", *p)


def probe_dir(tid, who, findings=(), shot=b"\x89PNG captura"):
    """Relatorio de sonda com uma captura de verdade (hash conferivel)."""
    d = path("reports", "ui", tid, who)
    os.makedirs(os.path.join(d, "shots"), exist_ok=True)
    with open(os.path.join(d, "shots", "nova-senha-w375.png"), "wb") as fh:
        fh.write(shot)
    s = {"path": "shots/nova-senha-w375.png", "sha256": ui_probe_io.sha256(os.path.join(d, "shots", "nova-senha-w375.png")),
         "route": "nova-senha", "width": 375}
    with open(os.path.join(d, "report.json"), "w", encoding="utf-8") as fh:
        json.dump({"schema_version": "0.1.0", "tool": "aisef ui_probe", "generated_at": "2026-11-28T01:00:00+00:00",
                   "routes": [{"name": "nova-senha", "url": "http://127.0.0.1:5173/reset"}], "widths": [375],
                   "findings": list(findings), "interactions": [{"route": "nova-senha", "width": 375, "target": ".mostrar-senha",
                                                                "gesture": "click", "ok": True, "detail": "a pagina mudou"}],
                   "shots": [s], "summary": {"by_rule": {}, "by_severity": {}, "worst": None}}, fh)
    return ".aisef/reports/ui/%s/%s/report.json" % (tid, who)


def rpt(rid, tid, agent, role, ref, verdict=None):
    r = {"report_id": rid, "task_id": tid, "agent": {"agent_id": agent, "agent_contract_version": 1, "role": role},
         "evidence": [{"id": "EV-1", "type": "ui_probe", "ref": ref, "secrets_redacted": True}]}
    if verdict:
        r["review"] = {"verdict": verdict}
    return r


try:
    # ------------------------------------------------------------ catalogo e agente gerado
    with open(aisef_catalog.CATALOG_PATH, encoding="utf-8") as fh:
        role = {r["id"]: r for r in json.load(fh)["roles"]}.get("ui-verifier")
    check("catalogo: ui-verifier e avaliador, ativo em todo projeto, sem ferramenta de edicao",
          role and role["kind"] == "evaluator" and role["activation"] == "always" and not {"Edit", "Write"} & set(role["tools"]))
    with open(os.path.join(ROOT, "plugins", "aisef", "agents", "ui-verifier.md"), encoding="utf-8") as fh:
        md = fh.read()
    check("agente gerado: roda a sonda de novo com saida propria, monta a prancha e cita o portao",
          "--out .aisef/reports/ui/<T-ID>/verify" in md and "ui_board.py" in md and "UI-VERIFY-MISSING" in md
          and "tools: Read, Grep, Glob, Bash" in md and "nao confia na prova de quem fez" in md)

    # ------------------------------------------------------------ revisores
    proj = os.path.join(work, "p")
    os.makedirs(proj)
    ap.init(proj, "PRJ-V", "verif", "dev")
    ap.activate_agents(proj)
    b = json.loads(json.dumps(aisef_new.EXAMPLES["feature"]))
    aisef_new.cmd_feature(proj, b)
    with open(path("contracts", "tasks", "T-011.json"), encoding="utf-8") as fh:
        t11 = json.load(fh)
    with open(path("contracts", "tasks", "T-010.json"), encoding="utf-8") as fh:
        t10 = json.load(fh)
    with open(path("contracts", "agents", "ui-verifier.json"), encoding="utf-8") as fh:
        check("primeira fatia de UI declarada cria o rascunho do ui-verifier (ativar e decisao do usuario)", json.load(fh)["status"] == "draft")
    check("projeto novo nao comeca com o ui-verifier (tier extended: backend puro nao o carrega)", role.get("tier") == "extended")
    check("despacho aponta o ui-verifier como inativo ate o usuario ativar",
          "ui-verifier" in aisef_review.plan(proj, t11)["inactive"])
    ap.activate_agents(proj, ["ui-verifier"])
    check("fatia de UI recebe o ui-verifier entre os revisores", "ui-verifier" in aisef_review.reviewers_for(proj, t11))
    check("fatia sem UI nao recebe o ui-verifier", "ui-verifier" not in aisef_review.reviewers_for(proj, t10))
    check("contrato gerado da fatia de UI ja lista o ui-verifier", "ui-verifier" in (t11.get("review") or {}).get("reviewers", []),
          t11.get("review"))

    # ------------------------------------------------------------ regras
    def rules(status, reports):
        t = json.loads(json.dumps(t11))
        t["state"]["status"] = status
        rep = cp.Report()
        r5.rules_ui({"project": path(), "tasks": {"T-011": t}, "reports": reports, "rep": rep})
        return [(f["rule"], f["message"]) for f in rep.findings if not f["rule"].startswith("UI-PREVIEW")]  # previa: test_ui_preview

    ex = rpt("RPT-T-011-1", "T-011", "implementer", "implementer", probe_dir("T-011", "probe"))
    ve = probe_dir("T-011", "verify")
    check("executada (antes da verificacao): sonda do executor basta", rules("executed", [ex]) == [])
    got = rules("validated", [ex])
    check("validada sem relatorio do ui-verifier: UI-VERIFY-MISSING", [g[0] for g in got] == ["UI-VERIFY-MISSING"], got)
    got = rules("validated", [ex, rpt("RPT-T-011-V1", "T-011", "ui-verifier", "ui-verifier", ve, "BLOCK")])
    check("ultimo veredito BLOCK: UI-VERIFY-MISSING (nao pode ficar validada)", got and got[0][0] == "UI-VERIFY-MISSING" and "BLOCK" in got[0][1], got)
    ok = rpt("RPT-T-011-V2", "T-011", "ui-verifier", "ui-verifier", ve, "APPROVE")
    check("APPROVE com sonda propria: nada", rules("validated", [ex, ok]) == [])
    check("WARNING tambem libera", rules("completed", [ex, dict(ok, review={"verdict": "WARNING"})]) == [])
    got = rules("validated", [ex, rpt("RPT-T-011-V3", "T-011", "ui-verifier", "ui-verifier", ex["evidence"][0]["ref"], "APPROVE")])
    check("verificador reaproveitou a sonda do executor: UI-VERIFY-SELF", any(g[0] == "UI-VERIFY-SELF" and "reaproveitou" in g[1] for g in got), got)
    got = rules("validated", [ex, rpt("RPT-T-011-V4", "T-011", "implementer", "ui-verifier", ve, "APPROVE")])
    check("verificacao assinada por quem executou: UI-VERIFY-SELF", any(g[0] == "UI-VERIFY-SELF" and "quem executou" in g[1] for g in got), got)
    with open(path("reports", "ui", "T-011", "verify", "shots", "nova-senha-w375.png"), "ab") as fh:
        fh.write(b"trocada")
    got = rules("validated", [ex, ok])
    check("captura trocada depois do relatorio: UI-EVIDENCE-TAMPERED", any(g[0] == "UI-EVIDENCE-TAMPERED" and "alterada" in g[1] for g in got), got)
    check("prova trocada e acusada mesmo antes da entrega (tarefa em andamento)",
          any(g[0] == "UI-EVIDENCE-TAMPERED" for g in rules("in_progress", [ex, ok])))

    # ------------------------------------------------------------ prancha de provas
    ve = probe_dir("T-011", "verify", findings=[{"id": "F-001", "rule": "UI-REFLOW", "severity": "high", "certainty": "high",
                                                 "route": "nova-senha", "width": 375, "message": "a pagina rola na horizontal",
                                                 "selector": ".tabela", "count": 1}])
    rp = os.path.join(proj, ve)
    notes = {"summary": "O formulario funciona; a tabela estoura no celular.",
             "walkthroughs": [{"title": "Trocar a senha no celular", "steps": [{"text": "Abrir o link", "shot": "shots/nova-senha-w375.png"}]}]}
    page, verdict, tampered = ui_board.build(rp, notes)
    check("prancha: achado high sem veredito informado vira BLOCK", verdict == "BLOCK" and "Bloqueada" in page)
    check("prancha: parecer em passos com a captura de cada passo e capturas por largura",
          "Trocar a senha no celular" in page and page.count('src="shots/nova-senha-w375.png"') >= 2 and "UI-REFLOW" in page)
    check("prancha: offline (nenhum recurso de fora) e com idioma e viewport", "http://" not in page.replace("http://127.0.0.1:5173/reset", "")
          and "https://" not in page and 'lang="pt-BR"' in page and "width=device-width" in page)
    check("prancha: provas intactas sem aviso", not tampered and 'role="alert"' not in page)
    with open(os.path.join(os.path.dirname(rp), "shots", "nova-senha-w375.png"), "ab") as fh:
        fh.write(b"x")
    page, verdict, tampered = ui_board.build(rp, notes, "APPROVE")
    check("prancha: captura alterada aparece como alerta no topo", tampered and 'role="alert"' in page)
    check("CLI da prancha sai 1 com prova alterada e grava index.html ao lado do relatorio",
          ui_board.main(["--report", rp]) == 1 and os.path.isfile(os.path.join(os.path.dirname(rp), "index.html")))

    # ------------------------------------------------------------ painel
    import build_panel
    out = os.path.join(work, "panel")
    build_panel.build(path(), out, HERE)
    with open(os.path.join(out, "panel-data.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    row = [t for t in data["tasks"] if t["task_id"] == "T-011"][0]
    target = os.path.normpath(os.path.join(out, row.get("ui_board", "")))
    check("painel: a fatia com prancha leva o link, relativo a pasta do painel",
          row.get("ui_board", "").endswith("reports/ui/T-011/verify/index.html") and os.path.isfile(target), row.get("ui_board"))
    check("painel: fatia sem prancha nao leva link", "ui_board" not in [t for t in data["tasks"] if t["task_id"] == "T-010"][0])
    with open(os.path.join(HERE, "index.html"), encoding="utf-8") as fh:
        check("painel: a gaveta da fatia mostra o link da prancha", "Prancha de provas da UI" in fh.read())
finally:
    shutil.rmtree(work, ignore_errors=True)

print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
