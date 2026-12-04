#!/usr/bin/env python3
"""Testes da R-07 (0.20): tokens 0.2 com direcao do usuario, temas, layout, icones, fontes e stack; tokens 0.1
continuam validos com aviso; o pacote de contexto leva os valores."""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import userlibs  # noqa: E402,F401
import jsonschema  # noqa: E402

fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


with open(os.path.join(HERE, "design-tokens.schema.v0.1.json"), encoding="utf-8") as fh:
    V = jsonschema.Draft202012Validator(json.load(fh))
with open(os.path.join(HERE, "fixtures", "design", "tokens-v0.2.example.json"), encoding="utf-8") as fh:
    v2 = json.load(fh)
errs = lambda d: [("/".join(map(str, e.path)) or "(raiz)") + ": " + e.message for e in V.iter_errors(d)]  # noqa: E731

check("exemplo 0.2 valido", errs(v2) == [], errs(v2)[:3])
for field in ("direction", "themes", "layout", "icons", "fonts", "stack"):
    d = copy.deepcopy(v2)
    d.pop(field)
    check("0.2 sem %s e invalido" % field, any(field in e for e in errs(d)))
d = copy.deepcopy(v2)
d["direction"]["references"] = []
check("0.2 sem nenhuma referencia e invalido (o gosto tem de ter sido perguntado)", errs(d))
d = copy.deepcopy(v2)
del d["themes"]["dark"]["danger"]
check("tema sem papel obrigatorio e invalido", errs(d))
d = copy.deepcopy(v2)
d["direction"]["density"] = "apertado"
check("densidade fora da lista e invalida", errs(d))
v1 = {k: v for k, v in v2.items() if k not in ("direction", "themes", "layout", "icons", "fonts", "stack", "empty_states")}
v1["schema_version"] = "0.1.0"
v1["components"] = ["Button", "StatusPill"]
v1["sources"] = ["user"]
check("tokens 0.1 continuam validos", errs(v1) == [], errs(v1)[:3])

# pacote de contexto: valores, direcao e sistema
import tempfile  # noqa: E402
import aisef_context as ac  # noqa: E402
proj = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.makedirs(os.path.join(proj, ".aisef", "design"))
with open(os.path.join(proj, ".aisef", "design", "tokens.json"), "w", encoding="utf-8") as fh:
    json.dump(v2, fh)
pack = ac._design_for(proj, {"task_id": "T-1", "touches": ["ui"]})
check("pacote leva os valores da escala e do espaco", pack["scale"]["2xl"] == "2rem" and pack["spacing"]["4"] == "16px")
check("pacote leva direcao, temas, layout, icones, fontes e stack",
      all(k in pack for k in ("direction", "themes", "layout", "icons", "fonts", "stack")) and pack["direction"]["density"] == "balanced")
check("pacote leva raio e breakpoints", pack["radius"]["md"] == "6px" and pack["breakpoints"]["md"] == 768)

# check: tokens 0.1 aprovados com UI aberta -> DESIGN-TOKENS-V1 (aviso)
import check_project as cp  # noqa: E402
import check_rules_2 as r2  # noqa: E402
with open(os.path.join(proj, ".aisef", "design", "tokens.json"), "w", encoding="utf-8") as fh:
    json.dump(dict(v1, status="approved", approval={"request_id": "APR-1"}), fh)
rep = cp.Report()
cx = {"project": os.path.join(proj, ".aisef"), "schemas_dir": HERE, "rep": rep,
      "approvals": {"APR-1": {"status": "approved", "request_type": "architecture_decision"}},
      "tasks": {"T-1": {"state": {"status": "ready"}, "touches": ["ui"], "assigned_agent": {"role": "implementer"}}}}
r2.rules_autoridade_de_design_arquitetura_detecta(cx)
got = [(f["rule"], f["severity"]) for f in rep.findings if f["rule"].startswith("DESIGN")]
check("tokens 0.1 aprovados com UI aberta: aviso DESIGN-TOKENS-V1", got == [("DESIGN-TOKENS-V1", "warning")], got)
with open(os.path.join(proj, ".aisef", "design", "tokens.json"), "w", encoding="utf-8") as fh:
    json.dump(dict(v2, status="approved", approval={"request_id": "APR-1"}), fh)
rep = cp.Report()
r2.rules_autoridade_de_design_arquitetura_detecta(dict(cx, rep=rep))
got = {f["rule"] for f in rep.findings if f["rule"].startswith("DESIGN")}
check("tokens 0.2 aprovados: sem DESIGN-TOKENS-V1; fonte self_host ausente vira DESIGN-FONT-NOT-LOADED (aviso)",
      got == {"DESIGN-FONT-NOT-LOADED"} and all(f["severity"] == "warning" for f in rep.findings if f["rule"] in got), got)
bad = dict(v2, status="approved", approval={"request_id": "APR-1"})
bad["themes"] = dict(v2["themes"], light=dict(v2["themes"]["light"], muted="#C8C8C8"))
with open(os.path.join(proj, ".aisef", "design", "tokens.json"), "w", encoding="utf-8") as fh:
    json.dump(bad, fh)
rep = cp.Report()
r2.rules_autoridade_de_design_arquitetura_detecta(dict(cx, rep=rep))
check("tema com texto apagado: DESIGN-CONTRAST (erro)", any(f["rule"] == "DESIGN-CONTRAST" and f["severity"] == "error" for f in rep.findings))
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
