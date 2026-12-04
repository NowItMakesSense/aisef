#!/usr/bin/env python3
"""Testes da R-12 (0.20): propostas fora dos tokens e o gosto do usuario nas previas pedem revisao dos tokens."""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_review as dr  # noqa: E402

fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def project():
    p = tempfile.mkdtemp(dir=WORK)
    os.makedirs(os.path.join(p, ".aisef", "design"))
    with open(os.path.join(p, ".aisef", "design", "tokens.json"), "w", encoding="utf-8") as fh:
        json.dump({"approval": {"request_id": "APR-1", "approved_at": "2026-12-01T10:00:00+00:00"}}, fh)
    return p


def put(p, tid, name, data):
    d = os.path.join(p, ".aisef", "reports", "ui", tid)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        json.dump(data, fh)


WORK = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
AT = "2026-12-03T10:00:00+00:00"
p = project()
check("nada acumulado: sem gatilho", dr.due(p) is None)
put(p, "T-1", "proposals.json", ["raio 12px", "sombra no cartao"])
check("2 propostas: ainda nao", dr.due(p) is None)
put(p, "T-2", "proposals.json", ["accent mais saturado"])
d = dr.due(p)
check("3 propostas em fatias diferentes: dispara, e e decisao do usuario", d and d["user_decision"] and "3 propostas" in d["reasons"][0], d)
p = project()
put(p, "T-1", "taste.json", [{"rating": 4, "aspects": ["Cor  apagada"], "at": AT}])
check("aspecto uma vez: nao dispara", dr.due(p) is None)
put(p, "T-2", "taste.json", [{"rating": 4, "aspects": ["cor apagada"], "at": AT}])
d = dr.due(p)
check("mesmo aspecto em 2 decisoes (sem diferenca de caixa e espaco): dispara", d and "cor apagada (2x)" in d["reasons"][0], d)
p = project()
put(p, "T-1", "taste.json", [{"rating": 2, "aspects": [], "at": AT}])
check("uma nota baixa so: nao dispara", dr.due(p) is None)
put(p, "T-2", "taste.json", [{"rating": 2, "aspects": [], "at": AT}])
d = dr.due(p)
check("media de beleza abaixo de 3 com 2 notas: dispara", d and "nota media" in d["reasons"][0], d)
p = project()
put(p, "T-1", "taste.json", [{"rating": 1, "aspects": ["feio"], "at": "2026-11-20T10:00:00+00:00"},
                             {"rating": 2, "aspects": ["feio"], "at": "2026-11-25T10:00:00+00:00"}])
check("sinais de antes da ultima aprovacao dos tokens nao contam", dr.due(p) is None, dr.summary(p)["reasons"])
s = dr.summary(p)
check("resumo traz a data de corte", s["since"].startswith("2026-12-01"))
import aisef_next  # noqa: E402
src = open(aisef_next.__file__, encoding="utf-8").read()
check("o next expoe o gatilho no guide", 'guide["design_review_due"]' in src)
shutil.rmtree(WORK, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
