#!/usr/bin/env python3
"""Testes da V-03: checagem de cara de IA (slop_report.py e a skill aisef-unslop). Cobre os achados com a linha certa
nas tres frentes, texto limpo sem achado, frente sem arquivo como "nao medida", unslop ausente, comparacao com a
checagem anterior, o schema do relatorio, que a checagem so le, o resumo do painel e a regra SLOP-REPORT-MISSING."""
import datetime
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.join(work, "user")   # sem unslop no ~ do teste
import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402
import slop_report as sr  # noqa: E402

fails = total = 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
UTC = datetime.timezone.utc


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def write(rel, text):
    p = os.path.join(proj, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def digest():
    h = hashlib.sha256()
    for dp, _, names in sorted(os.walk(proj)):
        if ".aisef" in dp:
            continue
        for n in sorted(names):
            with open(os.path.join(dp, n), "rb") as fh:
                h.update(n.encode() + fh.read())
    return h.hexdigest()


def at(minutes):
    return datetime.datetime(2026, 12, 1, 12, 0, tzinfo=UTC) + datetime.timedelta(minutes=minutes)


try:
    proj = os.path.join(work, "p")
    os.makedirs(os.path.join(proj, ".aisef"))
    write("README.md", "# Projeto\n\nInstale com pip.\n\nVale ressaltar que a ferramenta é robusta.\n\n"
          "Não é só um script, é uma plataforma.\n")
    write("docs/limpo.md", "# Guia\n\nRode `make test` antes do commit. O relatório fica em `out/`.\n")
    write("web/app.css", ".hero { background: linear-gradient(90deg, #7c3aed, #ec4899); }\n.ok { color: #111; }\n")
    write("web/index.html", "<main><h1>Transform your workflow today</h1><p>Lorem ipsum dolor sit amet</p></main>\n")
    write("src/app.py", "import os\n\n\ndef run():\n    try:\n        os.remove('x')\n    except Exception:\n        pass\n")
    before = digest()

    rep = sr.run(proj, now=at(0))
    fr = rep["fronts"]
    text = {(f["file"], f["line"], f["pattern"]) for f in fr["text"]["findings"]}
    check("'vale ressaltar' achado na linha certa", ("README.md", 5, "T-PT-VALE") in text, sorted(text))
    check("palavra de vitrine ('robusta') achada", ("README.md", 5, "T-PT-ROBUSTO") in text)
    check("contraste 'nao e X, e Y' achado", ("README.md", 7, "T-PT-NAO-E") in text)
    check("doc limpo nao tem achado", not [f for f in fr["text"]["findings"] if f["file"] == "docs/limpo.md"])
    check("texto da tela entra na frente de texto (hero cliche fica na UI)", any(f["file"] == "web/index.html" for f in fr["ui"]["findings"]))
    ui = {(f["file"], f["pattern"]) for f in fr["ui"]["findings"]}
    check("gradiente violeta achado no CSS", ("web/app.css", "U-VIOLET-GRADIENT") in ui, sorted(ui))
    check("lorem ipsum achado na marcacao", ("web/index.html", "U-LOREM") in ui)
    code = {(f["file"], f["line"], f["pattern"]) for f in fr["code"]["findings"]}
    check("erro engolido achado na linha do except", ("src/app.py", 7, "C-SWALLOW-PY") in code, sorted(code))
    check("toda frente com arquivo tem nota abaixo de 10", all(fr[f]["score"] is not None and fr[f]["score"] < 10 for f in sr.FRONTS),
          {f: fr[f]["score"] for f in sr.FRONTS})
    check("todo achado traz correcao", all(x["fix"] for f in sr.FRONTS for x in fr[f]["findings"]))
    check("unslop ausente: relatorio diz que so valeram os padroes do AISEF", fr["text"]["unslop"].startswith("nao instalado"))
    check("a checagem so le: nenhum arquivo do projeto mudou", digest() == before)
    check("relatorio gravado em .aisef/reports/slop", rep.get("path", "").startswith(".aisef/reports/slop/SLOP-"), rep.get("path"))
    check("primeira checagem sem tendencia", rep["previous"] is None and all(v is None for v in rep["trend"].values()))

    try:
        import jsonschema
        with open(os.path.join(HERE, "slop-report.schema.v0.1.json"), encoding="utf-8") as fh:
            val = jsonschema.Draft202012Validator(json.load(fh))
        with open(os.path.join(proj, rep["path"]), encoding="utf-8") as fh:
            saved = json.load(fh)
        errs = [e.message for e in val.iter_errors(saved)]
        check("relatorio respeita o schema", not errs, errs[:2])
        check("schema recusa nota acima de 10", list(val.iter_errors(dict(saved, fronts={"text": dict(saved["fronts"]["text"], score=11)}))) != [])
    except ImportError:
        print("jsonschema ausente: schema nao conferido")

    # ------------------------------------------------------------ frente sem arquivo e limpa
    empty = os.path.join(work, "vazio")
    os.makedirs(os.path.join(empty, "docs"))
    with open(os.path.join(empty, "docs", "a.md"), "w", encoding="utf-8") as fh:
        fh.write("# Uso\n\nRode o comando e leia a saida.\n")
    e = sr.run(empty, now=at(1))["fronts"]
    check("frente sem arquivo sai 'nao medida' (None), nunca 10", e["ui"]["score"] is None and e["code"]["score"] is None and not e["ui"]["measured"])
    check("texto limpo: nota 10 sem achado", e["text"]["score"] == 10.0 and not e["text"]["findings"], e["text"])

    # ------------------------------------------------------------ tendencia
    write("README.md", "# Projeto\n\nInstale com pip.\n\nA ferramenta guarda o estado em disco.\n\nUm script e uma API.\n")
    rep2 = sr.run(proj, now=at(10))
    check("segunda checagem aponta a anterior", rep2["previous"] == rep["generated_at"])
    check("texto corrigido: tendencia positiva", (rep2["trend"]["text"] or 0) > 0, rep2["trend"])
    check("frente --front so mede a pedida", list(sr.run(proj, fronts=("code",), now=at(11))["fronts"]) == ["code"])
    only = sr.run(proj, fronts=("text",), paths=["docs"], now=at(12))["fronts"]["text"]
    check("--paths restringe os arquivos", only["files"] == 1 and not only["findings"], only["files"])

    # ------------------------------------------------------------ unslop instalado (scanners falsos, saida JSON)
    sc = os.path.join(os.environ["HOME"], ".claude", "skills", "unslop", "scripts")
    os.makedirs(sc)
    with open(os.path.join(sc, "banned_phrase_scan.py"), "w", encoding="utf-8") as fh:
        fh.write("import json\nprint(json.dumps({'violations': [{'phrase': 'delve', 'category': 'ai_vocabulary', 'severity': 'hard', "
                 "'line_number': 3, 'context': 'we delve', 'suggestion': 'say look'}]}))\n")
    with open(os.path.join(sc, "structure_scan.py"), "w", encoding="utf-8") as fh:
        fh.write("import json\nprint(json.dumps({'flags': [{'metric': 'every_template_openers', 'severity': 'soft', "
                 "'detail': 'Every-template', 'suggestion': 'vary'}]}))\n")
    with open(os.path.join(sc, "wiki_sync.py"), "w", encoding="utf-8") as fh:
        fh.write("raise SystemExit('nao devia rodar')\n")
    nrep = len(os.listdir(os.path.join(proj, ".aisef", "reports", "slop")))
    u = sr.run(proj, fronts=("text",), paths=["docs"], now=at(13), save=False)["fronts"]["text"]
    pats = {(f["pattern"], f["line"], f["weight"]) for f in u["findings"]}
    check("unslop instalado: relatorio diz que foi usado", u["unslop"] == "usado")
    check("frase do unslop entra com linha e peso", ("UNSLOP-AI-VOCABULARY", 3, 2) in pats, pats)
    check("habito de estrutura do unslop entra na linha 1", ("UNSLOP-EVERY-TEMPLATE-OPENERS", 1, 1) in pats, pats)
    check("save=False nao grava relatorio", len(os.listdir(os.path.join(proj, ".aisef", "reports", "slop"))) == nrep)

    # ------------------------------------------------------------ painel
    lt = sr.latest(os.path.join(proj, ".aisef"))
    check("resumo do painel aponta a ultima checagem", lt and lt["path"].startswith("reports/slop/SLOP-") and lt["generated_at"] == at(12).isoformat(), lt)
    check("sem relatorio, o painel nao mostra a linha", sr.latest(os.path.join(work, "nada")) is None)
    try:
        import jsonschema
        with open(os.path.join(HERE, "panel-data.schema.v0.1.json"), encoding="utf-8") as fh:
            ps = json.load(fh)
        sub = dict(ps["properties"]["slop"], **{"$defs": ps["$defs"]})
        errs = [x.message for x in jsonschema.Draft202012Validator(sub).iter_errors(lt)]
        check("resumo do painel respeita o panel-data.schema", not errs, errs[:2])
    except ImportError:
        pass
    with open(os.path.join(HERE, "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    check("painel tem a linha 'Cara de IA' no Historico, so com dado", 'D.slop ? panel("p-slop", "Cara de IA"' in html)

    # ------------------------------------------------------------ regra SLOP-REPORT-MISSING
    adir = os.path.join(proj, ".aisef")

    def rules(cfg, status="awaiting_acceptance", last_event=at(5)):
        with open(os.path.join(adir, "config.json"), "w", encoding="utf-8") as fh:
            json.dump(cfg, fh)
        rp = cp.Report()
        r5.rules_slop({"project": adir, "rep": rp, "by": {"features": {"FEAT-001": ("f", {"state": {"status": status}})}},
                       "ev_by_feature": {"FEAT-001": [{"timestamp": last_event.isoformat()}]}})
        return [(f["rule"], f["severity"]) for f in rp.findings]

    on = {"slop_check": "on_acceptance"}
    check("sem config, nenhuma regra", rules({}) == [])
    check("checagem depois do ultimo trabalho: limpo", rules(on, last_event=at(5)) == [])
    check("trabalho depois da ultima checagem: SLOP-REPORT-MISSING (aviso)", rules(on, last_event=at(30)) == [("SLOP-REPORT-MISSING", "warning")])
    check("feature fora do aceite nao recebe o aviso", rules(on, status="in_execution", last_event=at(30)) == [])
    shutil.rmtree(os.path.join(adir, "reports", "slop"))
    check("sem nenhum relatorio: avisa", rules(on) == [("SLOP-REPORT-MISSING", "warning")])

    with open(os.path.join(ROOT, "plugins", "aisef", "skills", "aisef-unslop", "SKILL.md"), encoding="utf-8") as fh:
        skill = fh.read()
    check("skill diz que nunca edita na primeira passada", "nunca edita na primeira passada" in skill)
    check("skill cita a frente nao medida", "não medida" in skill)
finally:
    shutil.rmtree(work, ignore_errors=True)

print("\n%d/%d ok" % (total - fails, total))
sys.exit(1 if fails else 0)
