#!/usr/bin/env python3
"""Testes da P-02 e da P-06 (0.19): receita de UI por modo, mescla, skill ausente, UI-RECIPE-SKIPPED e sugestao de modo."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aisef_ui as au  # noqa: E402
import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402

fails = total = 0
ALL = lambda _n: True  # noqa: E731


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def task(modes=None, **kw):
    t = {"task_id": "T-1", "touches": ["ui"], "title": kw.pop("title", "Tela"), "objective": kw.pop("objective", "")}
    if modes:
        t["ui_design"] = {"modes": modes, "reference": "https://exemplo.test"}
    t.update(kw)
    return t


phases = lambda r: [p["phase"] for p in r]  # noqa: E731
check("page: entender, esbocar, construir, estressar, refinar, provar (esboco obrigatorio desde a 0.20)",
      phases(au.recipe_for(task(["page"]), installed=ALL)) == ["understand", "sketch", "build", "stress", "refine", "prove"])
rc = au.recipe_for(task(["recreate"]), installed=ALL)
check("recreate tem o esboco obrigatorio", "sketch" in phases(rc) and not next(p for p in rc if p["phase"] == "sketch")["optional"])
cc = au.recipe_for(task(["component"]), installed=ALL)
check("component tem o esboco opcional", next(p for p in cc if p["phase"] == "sketch")["optional"])
m = au.recipe_for(task(["page", "motion"]), installed=ALL)
check("page + motion: sem fase repetida, cada fase junta os dois modos", len(phases(m)) == len(set(phases(m)))
      and next(p for p in m if p["phase"] == "stress")["modes"] == ["page", "motion"])
check("a ordem do catalogo vale na mescla", phases(m) == [p for p in au.catalog()["phases"] if p in phases(m)])
mini = au.recipe_for(task(), installed=ALL)
check("fatia de UI sem modo: receita minima", phases(mini) == ["build", "stress", "refine", "prove"] and mini[0]["modes"] == [None])
check("fatia que nao toca UI: sem receita", au.recipe_for({"touches": ["api"]}) is None)
gone = au.recipe_for(task(["component"]), installed=lambda n: n != "break-ui")
st = next(p for p in gone if p["phase"] == "stress")["steps"][0]
check("skill ausente nao trava: fase com skipped_skill e a regra minima", not st["installed"] and "ausente" in st["skipped_skill"] and "80 caracteres" in st["rule"])
check("o comando leva o id da tarefa", "--task T-1" in au.recipe_for(task(["page"]), installed=ALL)[0]["steps"][0]["rule"])
check("o pacote nao traz texto de skill (so nome, comando e arquivo de referencia)", len(json.dumps(m)) < 6000 and "SKILL.md" not in json.dumps(m))
check("precedencia: tokens primeiro", au.precedence()[0].startswith("tokens"))

rep_ok = {"ui_recipe": [{"phase": p, "status": "done"} for p in ["build", "stress", "refine", "prove"]]}
check("receita completa: sem lacuna", au.recipe_gaps(task(), rep_ok) == [])
rep_bad = {"ui_recipe": [{"phase": "build", "status": "done"}, {"phase": "stress", "status": "skipped"}]}
gaps = au.recipe_gaps(task(), rep_bad)
check("fase pulada sem motivo e fase ausente sao lacunas", "stress: pulada sem motivo" in gaps and any(g.startswith("refine") for g in gaps), gaps)
check("pulada com motivo nao e lacuna", not [g for g in au.recipe_gaps(task(), {"ui_recipe": [{"phase": "stress", "status": "skipped", "reason": "sem dados variaveis"}]}) if g.startswith("stress")])
check("esboco opcional (component) nao e cobrado", not [g for g in au.recipe_gaps(task(["component"]), {"ui_recipe": []}) if g.startswith("sketch")])
check("esboco obrigatorio (page) e cobrado", [g for g in au.recipe_gaps(task(["page"]), {"ui_recipe": []}) if g.startswith("sketch")])
rep = cp.Report()
r5._recipe(rep, "tarefa T-1", task(), [rep_bad])
check("UI-RECIPE-SKIPPED dispara (aviso)", [(f["rule"], f["severity"]) for f in rep.findings] == [("UI-RECIPE-SKIPPED", "warning")], rep.findings)
rep = cp.Report()
r5._recipe(rep, "tarefa T-1", task(), [{"report_id": "R-antigo"}])
check("relatorio de antes da 0.19 (sem ui_recipe, sem modo): nao dispara", rep.findings == [])

s = au.suggest_modes(task(title="Tela da fila de aprovacoes"))
check("'tela' sugere page com confianca alta", s["modes"] == ["page"] and s["confidence"] == "high" and not s["ask"])
check("'tabela' sugere component", au.suggest_modes(task(title="Tabela de historico"))["modes"] == ["component"])
check("referencia anexada sugere recreate", "recreate" in au.suggest_modes(task(["page"], title="Pagina inicial"))["modes"])
check("'ao rolar' sugere motion", "motion" in au.suggest_modes(task(title="Cards entram ao rolar"))["modes"])
s = au.suggest_modes(task(title="Painel: token CSRF na aprovacao"))
check("T-035 (seguranca com cara de painel): vira pergunta, nao modo decidido", s["confidence"] == "low" and s["ask"] and "csrf" in s["ask"])
check("fatia sem UI: sem sugestao", au.suggest_modes({"touches": ["api"], "title": "Tela"}) is None)

with open(os.path.join(HERE, "..", "agents", "frontend.md"), encoding="utf-8") as fh:
    check("prompt gerado do frontend cita a receita", "mandatory.ui.recipe" in fh.read())
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
