#!/usr/bin/env python3
"""Testes da R-15 (0.20): a sonda coleta sinais de cara de template na tela renderizada e o slop_report os soma na
frente de interface. Sem Chrome, so a parte do relatorio roda."""
import functools
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp_client as cdp  # noqa: E402
import slop_report as sr  # noqa: E402
import ui_probe as up  # noqa: E402

fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
proj = os.path.join(work, "p")
rep_dir = os.path.join(proj, ".aisef", "reports", "ui", "T-1", "probe")
os.makedirs(rep_dir)
with open(os.path.join(rep_dir, "report.json"), "w", encoding="utf-8") as fh:
    json.dump({"visual": {"fila": [{"pattern": "U-R-ALL-CARDS", "weight": 2, "message": "tudo em card", "fix": "lista"},
                                   {"pattern": "U-R-FLAT-BUTTONS", "weight": 2, "message": "botoes iguais", "fix": "hierarquia"}]}}, fh)
os.makedirs(os.path.join(rep_dir, "..", "verify"))
with open(os.path.join(rep_dir, "..", "verify", "report.json"), "w", encoding="utf-8") as fh:
    json.dump({"visual": {"fila": [{"pattern": "U-R-ALL-CARDS", "weight": 2, "message": "tudo em card", "fix": "lista"}]}}, fh)
rf = sr.rendered(proj)
check("relatorio: um sinal por rota e padrao, mesmo com a sonda do executor e a do verificador",
      sorted(f["pattern"] for f in rf) == ["U-R-ALL-CARDS", "U-R-FLAT-BUTTONS"], rf)
rep = sr.run(proj, fronts=("ui",), save=False)
check("frente de interface medida pela tela renderizada mesmo sem arquivo de UI", rep["fronts"]["ui"]["measured"]
      and rep["fronts"]["ui"]["rendered"] == 2 and rep["fronts"]["ui"]["score"] < 10, rep["fronts"]["ui"])

import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402
A = os.path.join(proj, ".aisef")
with open(os.path.join(A, "config.json"), "w", encoding="utf-8") as fh:
    json.dump({"project_id": "P"}, fh)


def slop_rule():
    rep = cp.Report()
    r5.rules_slop({"project": A, "rep": rep, "ev_by_feature": {},
                   "by": {"features": {"FEAT-1": ("x", {"state": {"status": "awaiting_acceptance"}})}}})
    return [f["rule"] for f in rep.findings]


check("sem tokens e sem slop_check: checagem no aceite desligada (como antes)", slop_rule() == [])
os.makedirs(os.path.join(A, "design"))
with open(os.path.join(A, "design", "tokens.json"), "w", encoding="utf-8") as fh:
    fh.write("{}")
check("com tokens: checagem no aceite ligada por padrao", slop_rule() == ["SLOP-REPORT-MISSING"])
with open(os.path.join(A, "config.json"), "w", encoding="utf-8") as fh:
    json.dump({"project_id": "P", "slop_check": "off"}, fh)
check("slop_check off desliga mesmo com tokens", slop_rule() == [])

if not cdp.find_chrome():
    print("Chrome nao encontrado: coleta na tela pulada")
else:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(HERE, "fixtures", "ui")))
    srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_port
    with cdp.Browser() as b:
        page = b.page()
        for name in ("slop_bad", "slop_ok"):
            pr = up.Probe(page, os.path.join(work, name))
            pr.run([{"name": name, "url": base + name + ".html"}], [1440], [], [], zoom=False)
            got = sorted(x["pattern"] for x in pr.visual.get(name, []))
            if name == "slop_bad":
                check("tela de template: tudo em card, icone em circulo, grade de 3, gradiente roxo, sombras e botoes iguais",
                      got == ["U-R-ALL-CARDS", "U-R-FLAT-BUTTONS", "U-R-HEAVY-SHADOWS", "U-R-ICON-CIRCLE", "U-R-PURPLE-GRADIENT", "U-R-THREE-GRID"], got)
            else:
                check("tela com hierarquia e lista: nenhum sinal", got == [], got)
    srv.shutdown()
shutil.rmtree(work, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
