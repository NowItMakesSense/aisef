#!/usr/bin/env python3
"""AISEF ui_board (V-07): prancha de provas da verificacao de UI, um HTML unico ao lado do relatorio da sonda.

    python -I ui_board.py --report .aisef/reports/ui/T-012/verify/report.json --notes notas.json --verdict APPROVE

Mostra o veredito, os achados por gravidade com a captura contornada de cada um, os gestos com antes e depois, as
capturas da pagina inteira por largura lado a lado e o parecer do ui-verifier em passos (cada passo com captura).
Funciona offline (as imagens sao as da pasta shots/, por caminho relativo) e confere o hash de cada captura antes de
montar: prova alterada vira aviso no topo da prancha. O painel liga a prancha na gaveta da fatia.
notas.json: {"summary": str, "walkthroughs": [{"title": str, "steps": [{"text": str, "shot": "shots/x.png"}]}], "extra": [str]}
"""
import argparse
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_probe_io  # noqa: E402

VERDICTS = ("APPROVE", "WARNING", "BLOCK")
SEV_ORDER = ("critical", "high", "medium", "low")
LABEL = {"APPROVE": "Aprovada", "WARNING": "Aprovada com ressalvas", "BLOCK": "Bloqueada",
         "critical": "crítico", "high": "alto", "medium": "médio", "low": "baixo"}
CSS = """
:root{--bg:#f7f7f5;--card:#fff;--text:#1d1f23;--muted:#5b6170;--line:#dcdde2;--ok:#1f7a4d;--warn:#8a5a00;--bad:#b42318;--focus:#1d4ed8}
@media (prefers-color-scheme:dark){:root{--bg:#121418;--card:#1b1e24;--text:#e8e9ec;--muted:#a4a9b6;--line:#2c313a;--ok:#4cc38a;--warn:#e2b54a;--bad:#ff8b80;--focus:#8ab4ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1180px;margin:0 auto;padding:24px 16px 64px}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 12px}
.sub{color:var(--muted);margin:0}a{color:var(--focus)}a:focus-visible,summary:focus-visible,.strip:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.verdict{display:inline-block;margin:12px 0;padding:6px 12px;border-radius:8px;font-weight:600;border:1.5px solid currentColor}
.v-APPROVE{color:var(--ok)}.v-WARNING{color:var(--warn)}.v-BLOCK{color:var(--bad)}
.alert{border:1.5px solid var(--bad);color:var(--bad);border-radius:8px;padding:10px 12px;margin:12px 0}
.tbl{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:8px}
.tbl th,.tbl td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;min-width:0}
.card img{display:block;max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px;margin-top:8px}
.tag{display:inline-block;font-size:12.5px;padding:1px 8px;border-radius:999px;border:1px solid currentColor;margin-right:6px}
.s-critical,.s-high{color:var(--bad)}.s-medium{color:var(--warn)}.s-low{color:var(--muted)}
.mono{font-family:ui-monospace,Consolas,monospace;font-size:13px;overflow-wrap:anywhere}
.ba{display:grid;grid-template-columns:1fr 1fr;gap:8px}.ba figure{margin:0;min-width:0}.ba figcaption{font-size:13px;color:var(--muted)}
.strip{display:flex;gap:12px;overflow-x:auto;padding-bottom:8px;scrollbar-width:auto}
.strip figure{flex:none;margin:0;max-width:min(80vw,420px)}.strip img{max-height:560px;width:auto;max-width:100%;border:1px solid var(--line);border-radius:6px}
ol.steps li{margin:0 0 14px}ol.steps img{display:block;max-width:100%;height:auto;margin-top:6px;border:1px solid var(--line);border-radius:6px}
@media (max-width:560px){.ba{grid-template-columns:1fr}}
"""


def esc(x):
    return html.escape(str(x if x is not None else ""))


def img(path, alt):
    return '<img src="%s" alt="%s" loading="lazy">' % (esc(path), esc(alt)) if path else ""


def build(report_path, notes=None, verdict=None, title=None):
    with open(report_path, encoding="utf-8") as fh:
        rep = json.load(fh)
    notes = notes or {}
    tampered = ui_probe_io.verify_report(report_path)
    findings = sorted(rep.get("findings") or [], key=lambda f: (SEV_ORDER.index(f.get("severity", "low")), f.get("rule", "")))
    if verdict not in VERDICTS:
        worst = findings[0]["severity"] if findings else None
        verdict = "BLOCK" if worst in ("critical", "high") or any(not i.get("ok") for i in rep.get("interactions") or []) \
            else "WARNING" if worst == "medium" else "APPROVE"
    count = {s: sum(1 for f in findings if f.get("severity") == s) for s in SEV_ORDER}
    out = ['<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           "<title>%s</title><style>%s</style></head><body><main>" % (esc(title or "Prancha de provas da UI"), CSS),
           "<h1>%s</h1>" % esc(title or "Prancha de provas da UI"),
           '<p class="sub">Sonda em %s · %s · rotas: %s</p>' % (esc(rep.get("generated_at")), esc(rep.get("browser") or "Chrome"),
                                                               esc(", ".join(r["name"] for r in rep.get("routes") or []))),
           '<p class="verdict v-%s" role="status">%s</p>' % (verdict, LABEL[verdict])]
    if tampered:
        out.append('<div class="alert" role="alert"><b>Provas alteradas depois do relatório:</b> %s</div>' % esc("; ".join(tampered)))
    if notes.get("summary"):
        out.append("<p>%s</p>" % esc(notes["summary"]))
    out.append('<table class="tbl"><caption class="sub" style="text-align:left;padding:6px 0">Achados por gravidade</caption><tr>%s</tr><tr>%s</tr></table>'
               % ("".join("<th scope=col>%s</th>" % LABEL[s] for s in SEV_ORDER), "".join("<td>%d</td>" % count[s] for s in SEV_ORDER)))
    out.append("<h2>Achados (%d)</h2>" % len(findings))
    if not findings:
        out.append('<p class="sub">Nenhum achado nas larguras, no toque, no teclado e no zoom.</p>')
    out.append('<div class="cards">')
    for f in findings:
        shot = (f.get("shot") or {}).get("path")
        out.append('<article class="card"><span class="tag s-%s">%s</span><b>%s</b> <span class="sub">· %s px%s</span>'
                   '<p>%s</p><p class="mono">%s</p>%s</article>'
                   % (esc(f.get("severity")), esc(LABEL.get(f.get("severity"), f.get("severity"))), esc(f.get("rule")), esc(f.get("width")),
                      " · %d vezes" % f["count"] if f.get("count", 1) > 1 else "", esc(f.get("message")), esc(f.get("selector")),
                      img(shot, "%s em %s px: %s" % (f.get("rule"), f.get("width"), f.get("selector")))))
    out.append("</div>")
    inter = rep.get("interactions") or []
    out.append("<h2>Gestos declarados (%d)</h2>" % len(inter))
    for i in inter:
        cap = "%s em %s, %s px" % (i.get("gesture"), i.get("target"), i.get("width"))
        out.append('<section class="card" style="margin-bottom:12px"><span class="tag %s">%s</span><b class="mono">%s</b> <span class="sub">%s</span>'
                   '<div class="ba"><figure>%s<figcaption>antes</figcaption></figure><figure>%s<figcaption>depois</figcaption></figure></div></section>'
                   % ("s-low" if i.get("ok") else "s-high", "funciona" if i.get("ok") else "não funciona", esc(cap), esc(i.get("detail")),
                      img((i.get("before") or {}).get("path"), "antes: " + cap), img((i.get("after") or {}).get("path"), "depois: " + cap)))
    for w in notes.get("walkthroughs") or []:
        out.append("<h2>%s</h2><ol class=steps>" % esc(w.get("title")))
        for st in w.get("steps") or []:
            out.append("<li>%s%s</li>" % (esc(st.get("text")), img(st.get("shot"), st.get("text"))))
        out.append("</ol>")
    if notes.get("extra"):
        out.append("<h2>Outras observações</h2><ul>%s</ul>" % "".join("<li>%s</li>" % esc(x) for x in notes["extra"]))
    shots = rep.get("shots") or []
    out.append('<h2>Página inteira por largura</h2><div class="strip" tabindex="0" role="region" aria-label="Capturas por largura (role para o lado)">')
    for s in shots:
        out.append("<figure>%s<figcaption class=sub>%s · %s px</figcaption></figure>"
                   % (img(s.get("path"), "%s em %s px" % (s.get("route"), s.get("width"))), esc(s.get("route")), esc(s.get("width"))))
    out.append("</div></main></body></html>\n")
    return "".join(out), verdict, tampered


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True)
    ap.add_argument("--notes")
    ap.add_argument("--verdict", choices=VERDICTS)
    ap.add_argument("--title")
    ap.add_argument("--out", help="padrao: index.html ao lado do report.json")
    a = ap.parse_args(argv)
    notes = None
    if a.notes:
        with open(a.notes, encoding="utf-8") as fh:
            notes = json.load(fh)
    page, verdict, tampered = build(a.report, notes, a.verdict, a.title)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.report)), "index.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("prancha em %s - veredito %s%s" % (out, verdict, " - PROVAS ALTERADAS" if tampered else ""))
    return 1 if tampered else 0


if __name__ == "__main__":
    sys.exit(main())
