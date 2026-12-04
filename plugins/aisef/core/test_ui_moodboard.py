#!/usr/bin/env python3
"""Testes da R-05 e R-06 (0.20): prancha de referencias e esbocos, escolha do usuario antes do codigo
(pedido ui_sketch), a escolha no pacote, UI-SKETCH-MISSING e DESIGN-PAGE-REF-MISSING. Sem navegador."""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["AISEF_HOME"] = os.path.join(work, "home")
import aisef_context  # noqa: E402
import aisef_project as ap  # noqa: E402
import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402
import ui_moodboard as um  # noqa: E402
import ui_reference as ur  # noqa: E402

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


proj = os.path.join(work, "p")
os.makedirs(proj)
ap.init(proj, "PRJ-M", "moodboard", "dev")
root = ap.aisef_dir(proj)
with open(os.path.join(HERE, "fixtures", "design", "tokens-v0.2.example.json"), encoding="utf-8") as fh:
    tokens = json.load(fh)
os.makedirs(os.path.join(root, "design"), exist_ok=True)
with open(os.path.join(root, "design", "tokens.json"), "w", encoding="utf-8") as fh:
    json.dump(tokens, fh)
TID = "T-030"
UB = {"routes": [{"name": "fila", "path": "/"}], "widths": {}, "overflow": [], "interactions": [], "states": []}
TASK = {"task_id": TID, "feature_id": "FEAT-1", "title": "Tela da fila", "touches": ["ui"], "state": {"status": "executed"},
        "ui_behavior": UB, "ui_design": {"modes": ["page"]}}
ap.write_json(os.path.join(root, "contracts", "tasks", TID + ".json"), TASK)


def rules(task, fn):
    rep = cp.Report()
    st = task["state"]["status"]
    if fn == "sketch":
        r5._sketch(rep, "tarefa " + TID, TID, task, st, root)
    else:
        r5._modes(rep, "tarefa " + TID, root, task)
    return [f["rule"] for f in rep.findings]


# R-05: tela page sem referencia nenhuma
check("page sem referencia (nem da tela nem do projeto): DESIGN-PAGE-REF-MISSING", "DESIGN-PAGE-REF-MISSING" in rules(TASK, "modes"))
png = os.path.join(work, "ref.png")
with open(png, "wb") as fh:
    fh.write(b"\x89PNG\r\n\x1a\n" + b"2" * 30)
ur.add(proj, "hierarquia entre titulo, contadores e lista", image=png, name="painel-bom")
check("com referencia do projeto: sem o aviso", "DESIGN-PAGE-REF-MISSING" not in rules(TASK, "modes"))

# R-06: prancha
path, vs = um.build(proj, None)
html = open(path, encoding="utf-8").read()
check("prancha do projeto: direcao, referencias com o porque e especime nos dois temas",
      "preciso" in html and "painel-bom" in html and "hierarquia entre" in html and html.count('class="spec"') == 2
      and "Evitar:" in html)
check("sem tarefa, sem secao de variantes", "Variantes de esboço" not in html)
vdir = os.path.join(um.sketch_dir(proj, TID), "variants")
os.makedirs(vdir)
with open(os.path.join(vdir, "a-lista-densa.html"), "w", encoding="utf-8") as fh:
    fh.write("<!doctype html><title>Lista densa com contadores no topo</title><p>a</p>")
check("menos de 2 variantes: pedido recusado", "2 a 3 variantes" in (raises(lambda: um.request(proj, TID)) or ""))
with open(os.path.join(vdir, "b-cartoes.html"), "w", encoding="utf-8") as fh:
    fh.write("<!doctype html><title>Cartoes com diff lado a lado</title><p>b</p>")
path, vs = um.build(proj, TID)
html = open(path, encoding="utf-8").read()
check("prancha da fatia: duas variantes em iframe isolado (sandbox) com o titulo", len(vs) == 2 and html.count("<iframe") == 2
      and "sandbox" in html and "Lista densa com contadores" in html)

check("entregue sem esboco escolhido: UI-SKETCH-MISSING", rules(TASK, "sketch") == ["UI-SKETCH-MISSING"])
req = um.request(proj, TID)
check("pedido ui_sketch pendente com uma opcao por variante", req["status"] == "pending" and [o["option_id"] for o in req["options"]]
      == ["a-lista-densa", "b-cartoes"])
ap.decide(proj, req["request_id"], "select_option", option="b-cartoes", note="contadores maiores")
dec = um.decision(proj, TID)
check("escolha gravada com hash da variante e o comentario", dec["variant"] == "b-cartoes" and dec["sha256"] and dec["note"] == "contadores maiores")
check("com a escolha: sem UI-SKETCH-MISSING", rules(TASK, "sketch") == [])
pack = aisef_context._ui_for(dict(TASK, state={"status": "in_progress"}), [], proj)
check("o executor recebe a escolha no pacote (mandatory.ui.sketch)", pack["sketch"]["variant"] == "b-cartoes")
skip = dict(TASK, ui_design={"modes": ["page"], "sketch": "skip"}, task_id="T-031")
check("esboco dispensado sem motivo: erro", rules(skip, "sketch") == ["UI-SKETCH-MISSING"])
skip["ui_design"]["sketch_skip_reason"] = "so troca o texto de um botao numa tela que ja existe"
check("esboco dispensado com motivo: passa", rules(skip, "sketch") == [])
comp = dict(TASK, ui_design={"modes": ["component"]}, task_id="T-032")
check("component nao e cobrado", rules(comp, "sketch") == [])
check("fatia concluida (de antes da 0.20) nao e cobrada", rules(dict(TASK, task_id="T-033", state={"status": "completed"}), "sketch") == [])

shutil.rmtree(work, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
