#!/usr/bin/env python3
"""Testes da R-13 (0.20): a UI nao escapa dos portoes. Caminho rapido recusa arquivo de interface, a triagem leva
UI a lean, tarefa nova de UI sem ui_behavior nao e entregue e codar UI sem design aprovado e erro."""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["AISEF_HOME"] = os.path.join(work, "home")
import aisef_project as ap  # noqa: E402
import aisef_triage as tr  # noqa: E402
import aisef_ui  # noqa: E402
import check_project as cp  # noqa: E402
import check_rules_2 as r2  # noqa: E402
import check_rules_5 as r5  # noqa: E402

fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def raises(fn):
    try:
        fn()
    except SystemExit as e:
        return str(e)
    return None


check("caminhos de UI reconhecidos (css, tsx, html, glob com extensao)",
      tr.ui_paths(["src/panel/panel.css", "web/App.tsx", "pages/**/*.vue", "src/api.py", "src/**"]) == ["src/panel/panel.css", "web/App.tsx", "pages/**/*.vue"])
path, why = tr.compute(paths=["src/panel/panel.css"], changes=["config_local"], files=1, lines=4)
check("triagem: ajuste pequeno em CSS vai para lean, nao quick", path == "lean" and "interface" in why[0], (path, why))
path, _ = tr.compute(paths=["src/panel/panel.html"], changes=["typo"], files=1, lines=1)
check("triagem: so typo em arquivo de UI continua quick", path == "quick")
check("caminho rapido recusa arquivo de interface", "interface" in (raises(lambda: aisef_ui.refuse_quick(["packages/x/panel-html.ts", "src/a.css"])) or ""))
check("caminho rapido aceita o resto", raises(lambda: aisef_ui.refuse_quick(["src/api.py"])) is None)

brief = [{"id": "T-1", "touches": ["ui"], "criteria": {}}, {"id": "T-2", "touches": ["api"], "criteria": {}}]
proj = os.path.join(work, "p")
os.makedirs(proj)
ap.init(proj, "PRJ-G", "gates", "dev")
aisef_ui.add_criteria(proj, brief)
check("tarefa de UI nova sai marcada com ui_gates 0.20; a de API nao", brief[0].get("ui_gates") == "0.20" and "ui_gates" not in brief[1])

UB = {"routes": [{"name": "a", "path": "/"}], "widths": {}, "overflow": [], "interactions": [], "states": []}


def ui_rules(task):
    rep = cp.Report()
    r5.rules_ui({"project": ap.aisef_dir(proj), "tasks": {"T-1": task}, "reports": [], "rep": rep})
    return [(f["rule"], f["severity"]) for f in rep.findings if f["rule"] == "UI-BEHAVIOR-MISSING"]


new = {"task_id": "T-1", "touches": ["ui"], "ui_gates": "0.20", "state": {"status": "executed"}}
check("tarefa 0.20 entregue sem ui_behavior: erro", ui_rules(new) == [("UI-BEHAVIOR-MISSING", "error")])
old = {"task_id": "T-1", "touches": ["ui"], "state": {"status": "executed"}}
check("tarefa antiga entregue sem ui_behavior: nada novo (compatibilidade)", ui_rules(old) == [])
check("tarefa 0.20 aberta sem ui_behavior: so o aviso de antes", ui_rules(dict(new, state={"status": "ready"})) == [("UI-BEHAVIOR-MISSING", "warning")])


def design_rules(status, gates=True):
    rep = cp.Report()
    t = {"state": {"status": status}, "touches": ["ui"], "assigned_agent": {"role": "implementer"}}
    if gates:
        t["ui_gates"] = "0.20"
    r2.rules_autoridade_de_design_arquitetura_detecta({"project": ap.aisef_dir(proj), "schemas_dir": HERE, "rep": rep,
                                                        "approvals": {}, "tasks": {"T-1": t}})
    return [(f["rule"], f["severity"]) for f in rep.findings if f["rule"] == "DESIGN-MISSING"]


check("fatia de UI 0.20 em andamento sem design aprovado: erro", design_rules("in_progress") == [("DESIGN-MISSING", "error")])
check("fatia de UI pronta (ainda nao comecou): aviso", design_rules("ready") == [("DESIGN-MISSING", "warning")])
check("fatia antiga em andamento: aviso, como antes", design_rules("in_progress", gates=False) == [("DESIGN-MISSING", "warning")])
shutil.rmtree(work, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
