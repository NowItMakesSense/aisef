#!/usr/bin/env python3
"""Testes da R-08 (0.20): com tokens 0.2 o design_check enxerga hsl/oklch, nomes CSS, Tailwind, escala, sombra,
var() sem definicao, fonte de reserva nao declarada, fonte que nao carrega e contraste dos temas. Tokens 0.1 seguem
com o scan antigo (nada de enxurrada de violacoes em projeto antigo)."""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_check as dc  # noqa: E402
import design_rules as dr  # noqa: E402

fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


with open(os.path.join(HERE, "fixtures", "design", "tokens-v0.2.example.json"), encoding="utf-8") as fh:
    V2 = json.load(fh)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))


def project(files, tokens):
    p = tempfile.mkdtemp(dir=work)
    os.makedirs(os.path.join(p, ".aisef", "design"))
    with open(os.path.join(p, ".aisef", "design", "tokens.json"), "w", encoding="utf-8") as fh:
        json.dump(tokens, fh)
    for rel, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(p, rel)) or p, exist_ok=True)
        with open(os.path.join(p, rel), "w", encoding="utf-8") as fh:
            fh.write(text)
    return p


def kinds(files, tokens=V2):
    return [(v["kind"], v["value"]) for v in dc.scan(project(files, tokens))]


# conversoes
check("hsl: vermelho, verde CSS e cinza convertem certo", (dr.hsl_hex(0, 100, 50), dr.hsl_hex(120, 100, 25), dr.hsl_hex(0, 0, 50))
      == ("ff0000", "008000", "808080"), (dr.hsl_hex(0, 100, 50), dr.hsl_hex(120, 100, 25)))
check("oklch branco puro vira ffffff", dr.oklch_hex(1, "", 0, 0) == "ffffff")
check("contraste preto x branco = 21:1", round(dr.contrast("#000000", "#ffffff"), 1) == 21.0)

OK_CSS = (":root{--fg:#1C1C1A;--accent:#1D4ED8}\n"
          ".b{color:var(--fg);background:#FFFFFF;padding:8px 16px;margin:0;gap:12px;font-size:0.875rem;border-radius:6px}\n"
          ".t{font-family:\"IBM Plex Sans\", system-ui}\n")
check("css dentro dos tokens 0.2: nada", kinds({"web/a.css": OK_CSS}) == [], kinds({"web/a.css": OK_CSS}))
got = kinds({"web/b.css": ".x{color:hsl(0, 100%, 50%);background:oklch(0.6 0.2 30)}\n.y{color: crimson}\n"})
check("hsl, oklch e nome CSS fora dos tokens", [k for k, _ in got] == ["color", "color", "color"], got)
got = kinds({"web/c.tsx": '<div className="bg-blue-500 text-[#123456] hover:border-rose-300 p-4" />'})
check("Tailwind: paleta padrao (com variante hover:) e valor arbitrario fora dos tokens, cada um uma vez",
      sorted(v for _, v in got) == ["#123456", "bg-blue-500", "hover:border-rose-300"], got)
got = kinds({"web/c2.tsx": '<div className="bg-accent text-fg text-[#1D4ED8]" />'})
check("Tailwind: classe mapeada nos tokens e hex dos tokens passam", got == [], got)
got = kinds({"web/d.css": ".z{padding:7px;font-size:15px;border-radius:3px;gap:var(--g)}\n"})
check("escala: espacamento, tamanho de fonte e raio fora; var() sem definicao",
      sorted(k for k, _ in got) == ["font_size", "radius", "spacing", "var"], got)
got = kinds({"web/e.css": ".w{padding:calc(1rem + 2px);margin:-16px;font-size:1rem}\n"})
check("calc() nao e cobrado e valor negativo da escala passa", got == [], got)
tok = copy.deepcopy(V2)
tok["shadows"] = {"popover": "0 4px 12px rgba(0,0,0,.12)"}
got = kinds({"web/f.css": ".p{box-shadow:0 4px 12px rgba(0,0,0,.12)}\n.q{box-shadow:0 10px 30px black}\n"}, tok)
check("sombra fora dos tokens", [k for k, _ in got if k == "shadow"] == ["shadow"], got)
got = kinds({"web/g.css": ".t{font-family:Arial, sans-serif}\n"})
check("tokens 0.2: Arial fora do fallback declarado e violacao", ("font", "Arial") in got, got)
v1 = {k: v for k, v in V2.items() if k not in ("direction", "themes", "layout", "icons", "fonts", "stack", "empty_states")}
v1.update(schema_version="0.1.0", components=["Button"], sources=["user"])
got = kinds({"web/h.css": ".t{font-family:Arial;padding:7px;color:crimson}\n", "web/h.tsx": '<i className="bg-blue-500"/>'}, v1)
check("tokens 0.1: scan antigo, sem as regras novas", got == [], got)

# fontes
p = project({"web/i.css": OK_CSS}, V2)
bad = dr.font_loading(p, dc.ui_files(p, [], []), V2)
check("self_host sem arquivo nem @font-face: acusa os dois", any("ausente" in b["value"] for b in bad)
      and any("@font-face" in b["value"] for b in bad), bad)
face = "@font-face{font-family:\"IBM Plex Sans\";src:url(/fonts/IBMPlexSans-Regular.woff2)}\n@font-face{font-family:'IBM Plex Mono';src:url(x)}\n"
p = project({"web/i.css": face + OK_CSS, "public/fonts/IBMPlexSans-Regular.woff2": "x", "public/fonts/IBMPlexMono-Regular.woff2": "x"}, V2)
check("arquivo presente e @font-face declarado: carrega", dr.font_loading(p, dc.ui_files(p, [], []), V2) == [])
pdf = dict(V2, typography=dict(V2["typography"], families=dict(V2["typography"]["families"], resume="Arimo")))
got = dr.font_loading(p, dc.ui_files(p, [], []), pdf)
check("familia que nenhuma pagina usa (fonte do PDF) nao pede @font-face", got == [], got)

# contraste
check("temas do exemplo passam no contraste", dr.theme_contrast(V2) == [], dr.theme_contrast(V2))
t = copy.deepcopy(V2)
t["themes"]["light"]["muted"] = "#B0B0B0"
bad = dr.theme_contrast(t)
check("texto apagado abaixo de 4,5:1 e acusado com a razao", bad and bad[0]["fg"] == "muted" and bad[0]["ratio"] < 4.5, bad)
rc = dc.main(["contrast", "--project", project({}, t)])
check("CLI contrast sai 1 com par abaixo do minimo", rc == 1)

shutil.rmtree(work, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
