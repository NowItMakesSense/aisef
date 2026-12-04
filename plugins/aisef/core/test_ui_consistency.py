#!/usr/bin/env python3
"""Testes da R-14 (0.20): prancha da feature, base aprovada por rota e componente duplicado."""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_consistency as uc  # noqa: E402

fails = total = 0
PNG = b"\x89PNG\r\n\x1a\n" + b"9" * 20


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(data, bytes):
        open(path, "wb").write(data)
    else:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(data if isinstance(data, str) else json.dumps(data))


proj = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
A = os.path.join(proj, ".aisef")
for tid, route in (("T-1", "fila"), ("T-2", "historico")):
    write(os.path.join(A, "contracts", "tasks", tid + ".json"), {"task_id": tid, "feature_id": "FEAT-9", "title": "tela " + route})
    for w in (375, 768, 1440):
        write(os.path.join(A, "reports", "ui", tid, "probe", "shots", "%s-w%d.png" % (route, w)), PNG)
    write(os.path.join(A, "reports", "ui", tid, "probe", "report.json"),
          {"routes": [{"name": route}], "shots": [{"route": route, "width": w, "path": "shots/%s-w%d.png" % (route, w)} for w in (375, 768, 1440)]})
write(os.path.join(A, "contracts", "tasks", "T-3.json"), {"task_id": "T-3", "feature_id": "FEAT-OUTRA"})
path, n = uc.board(proj, "FEAT-9")
html = open(path, encoding="utf-8").read()
check("prancha da feature: as duas rotas, 3 larguras cada, so da feature", n == 2 and html.count("<img") == 6 and "historico" in html and "T-3" not in html)

pdir = os.path.join(A, "reports", "ui", "T-1", "preview")
write(os.path.join(pdir, "img", "depois-fila-w375.png"), PNG)
write(os.path.join(pdir, "manifest.json"), {"rows": [{"route": "fila", "width": 375, "after": "img/depois-fila-w375.png"}]})
done = uc.record_baseline(proj, "T-1")
check("previa aprovada vira base da rota, com hash e origem", done == ["fila-w375.png"]
      and json.load(open(os.path.join(uc.baseline_dir(proj), "manifest.json")))["fila-w375.png"]["task_id"] == "T-1")
check("outra fatia na mesma rota recebe a base", (uc.baseline_for(proj, "fila", 375, exclude_task="T-5") or {}).get("task_id") == "T-1")
check("a propria fatia nao se compara com a propria base", uc.baseline_for(proj, "fila", 375, exclude_task="T-1") is None)

write(os.path.join(proj, "src", "components", "StatusPill.tsx"), "export function StatusPill(){}")
write(os.path.join(proj, "src", "panel", "status-pill.ts"), "export const x = 1")
write(os.path.join(proj, "src", "panel", "Toast.tsx"), "export function Toast(){}")
dup = uc.duplicates(proj, ["src/panel/status-pill.ts", "src/panel/Toast.tsx"])
check("arquivo novo com o nome de componente que ja existe (outra grafia) e acusado; nome unico passa",
      dup == [("src/panel/status-pill.ts", "src/components/StatusPill.tsx")], dup)
write(os.path.join(proj, "src", "a", "index.ts"), "x")
write(os.path.join(proj, "src", "b", "index.ts"), "y")
check("nomes genericos (index, app, utils) nao contam", uc.duplicates(proj, ["src/b/index.ts"]) == [])
shutil.rmtree(proj, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
