#!/usr/bin/env python3
"""AISEF ui_preview_html (P-04 e R-11): o HTML offline da previa da fatia de UI.

Antes x depois x referencia por rota e largura, o esboco escolhido, o parecer do design-critic, o pior caso, o diff
resumido, a sonda, as propostas fora dos tokens e as perguntas de gosto que o usuario responde ao decidir."""
import html
import json

CSS = """:root{--bg:#f7f7f5;--card:#fff;--text:#1d1f23;--muted:#5b6170;--line:#dcdde2;--accent:#1d4ed8;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--bg:#121418;--card:#1b1e24;--text:#e8e9ec;--muted:#a4a9b6;--line:#2c313a;--accent:#8ab4ff;--warn:#e2b54a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1240px;margin:0 auto;padding:24px 16px 64px}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 12px}h3{font-size:15px;margin:0 0 8px}
.sub{color:var(--muted);margin:0}a{color:var(--accent)}a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;margin-bottom:12px}
.pair>div{min-width:0}.pair img{display:block;max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px}
.empty{display:grid;place-items:center;min-height:120px;border:1px dashed var(--line);border-radius:6px;color:var(--muted)}
.tbl{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line)}.tbl th,.tbl td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
.wrap{overflow-x:auto}.note{border-left:4px solid var(--warn);background:var(--card);padding:8px 12px;margin:8px 0;overflow-wrap:anywhere}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:12px}.grid img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px}
.ref img{max-width:100%;height:auto}.decide{background:var(--card);border:2px solid var(--accent);border-radius:10px;padding:12px 16px;margin-top:32px}code{overflow-wrap:anywhere}"""


def _img(src, alt):
    return '<img src="%s" alt="%s" loading="lazy">' % (html.escape(src), html.escape(alt)) if src else ""


def render(man, task):
    e = html.escape
    tid, out = man["task_id"], []
    out.append("<h1>Prévia de %s, tentativa %d</h1><p class=\"sub\">%s</p><p class=\"sub\">Gerada em %s. Só você aprova: "
               "a fatia não segue para validação sem a sua decisão.</p>"
               % (e(tid), man["attempt"], e(task.get("title") or ""), e(man["generated_at"])))
    if man.get("feedback"):
        out.append("<h2>O que você pediu antes</h2>" + "".join('<p class="note">Tentativa %s: %s</p>' % (e(str(f.get("attempt"))), e(f.get("note") or ""))
                                                              for f in man["feedback"]))
    refs, crit, sk = man.get("references") or [], man.get("critique"), man.get("sketch")
    if refs or sk:
        chosen = [r for r in refs if not r["name"].startswith("candidata-")]
        out.append("<h2>%s</h2>" % ("Referências e esboço" if chosen or sk else "Referências candidatas"))
        if refs and not chosen:
            out.append('<p class="note">Estas referências foram propostas pelo agente: você ainda não escolheu nenhuma. '
                       'Diga quais combinam com o que você quer (e o que não quer) para a próxima versão.</p>')
        if sk:
            out.append('<p>Esboço escolhido: <strong>%s</strong>%s%s</p>' % (e(sk.get("variant") or ""),
                       ' · <a href="%s">abrir o esboço</a>' % e(sk["href"]) if sk.get("href") else "",
                       ' · seu comentário: "%s"' % e(sk["note"]) if sk.get("note") else ""))
        if refs:
            out.append('<div class="grid">%s</div>' % "".join(
                '<figure class="ref">%s<figcaption><strong>%s</strong>: %s</figcaption></figure>' % (_img(r["img"], "referencia " + r["name"]), e(r["name"]), e(r["why"]))
                for r in refs))
    if crit:
        sc = crit.get("scores") or {}
        NAMES = {"fidelity": "fidelidade à referência", "hierarchy": "hierarquia", "rhythm": "ritmo e espaço", "typography": "tipografia",
                 "color": "cor", "consistency": "consistência", "template_smell": "sem cara de template"}
        out.append('<h2>Parecer do crítico de design: %s</h2><div class="wrap"><table class="tbl"><thead><tr><th>Eixo</th><th>Nota (1 a 5)</th></tr></thead><tbody>%s</tbody></table></div>%s'
                   % (e(crit.get("verdict") or ""), "".join("<tr><td>%s</td><td>%s</td></tr>" % (e(NAMES.get(k, k)), e(str(v))) for k, v in sc.items()),
                      "".join('<p class="note">%s</p>' % e(f) for f in crit.get("fixes") or [])))
    out.append("<h2>Antes e depois</h2>")
    if not man["rows"]:
        out.append('<p class="empty">Sem capturas nas larguras 375, 768 e 1440 px.</p>')
    for r in man["rows"]:
        b = _img(r["before"], "antes: %s em %d px" % (r["route"], r["width"])) or '<p class="empty">%s</p>' % e(r["before_note"] or "sem captura")
        a = _img(r["after"], "depois: %s em %d px" % (r["route"], r["width"])) or '<p class="empty">sem captura</p>'
        ref = ('<div><h3>Referência · %s</h3>%s</div>' % (e(refs[0]["name"]), _img(refs[0]["img"], "referencia"))) if refs and r["width"] == 1440 else ""
        if r.get("baseline"):
            ref += '<div><h3>Aprovada antes em %s · %d px</h3>%s</div>' % (e(r.get("baseline_task") or ""), r["width"], _img(r["baseline"], "base aprovada"))
        out.append('<section class="pair" aria-label="%s em %d px"><div><h3>Antes · %s · %d px</h3>%s</div><div><h3>Depois · %s · %d px</h3>%s</div>%s</section>'
                   % (e(r["route"]), r["width"], e(r["route"]), r["width"], b, e(r["route"]), r["width"], a, ref))
    if man.get("previous"):
        p = man["previous"]
        out.append('<h2>Tentativa anterior (%d)</h2><p><a href="%s">Abrir a prévia anterior</a></p><div class="grid">%s</div>'
                   % (p["attempt"], e(p["index"]), "".join(_img(x, "tentativa anterior") for x in p["after"])))
    out.append("<h2>Pior caso</h2>")
    out.append('<div class="grid">%s</div>' % "".join(_img(s, "pior caso") for s in man["stress"]) if man["stress"]
               else '<p class="note">Sem capturas do pior caso em .aisef/reports/ui/%s/stress/: a fase "estressar" não deixou prova.</p>' % e(tid))
    out.append("<h2>O que mudou no código</h2>")
    if man["changed"]:
        out.append('<div class="wrap"><table class="tbl"><thead><tr><th>Arquivo</th><th>+</th><th>−</th></tr></thead><tbody>%s</tbody></table></div>'
                   % "".join("<tr><td><code>%s</code>%s</td><td>%s</td><td>%d</td></tr>" % (e(f["path"]), " (novo)" if f.get("new") else "",
                                                                     "binário" if f.get("binary") else f["added"], f["removed"])
                             for f in man["changed"]))
        out.append('<p class="sub">%d arquivo(s), +%d −%d desde <code>%s</code>.</p>' % (len(man["changed"]), sum(f["added"] for f in man["changed"]),
                                                                                    sum(f["removed"] for f in man["changed"]), e(man["diff_base"][:12])))
    else:
        out.append('<p class="sub">Nenhum arquivo mudado desde <code>%s</code>.</p>' % e(man["diff_base"][:12]))
    pr = man["probe"]
    out.append("<h2>Como a sonda viu</h2><p>%s. <a href=\"%s\">Relatório da sonda</a>%s</p>"
               % (e(", ".join("%d %s" % (n, s) for s, n in sorted(pr["findings"].items())) or "Nenhum achado"), e(pr["report"]),
                  ' · <a href="%s">Prancha de provas</a>' % e(pr["board"]) if pr.get("board") else ""))
    out.append("<h2>Propostas fora dos tokens</h2>")
    out.append("".join('<p class="note">%s</p>' % e(p if isinstance(p, str) else json.dumps(p, ensure_ascii=False)) for p in man["proposals"])
               or '<p class="sub">Nenhuma: tudo dentro da autoridade de design.</p>')
    out.append('<section class="decide"><h2>Sua decisão</h2><ol>'
               '<li><strong>Está certa?</strong> Faz o que devia, em todas as larguras.</li>'
               '<li><strong>Está bonita?</strong> Dê uma nota de 1 a 5.</li>'
               '<li><strong>Parece com a referência e com o esboço que você escolheu?</strong></li>'
               '<li><strong>O que você mudaria?</strong> Ex.: "cor apagada", "muito denso", "título pequeno".</li></ol>'
               '<p>Aprovar libera a validação. Pedir mudança volta a fatia para o executor com o seu comentário, como nova '
               'tentativa. A nota e os aspectos ficam registrados: quando se repetem, viram proposta de revisão dos tokens.</p>'
               '<p>Responda no chat ou no Approval Center (pedido <code>ui_preview</code> de %s).</p></section>' % e(tid))
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><title>Prévia %s</title><style>%s</style></head><body><main>%s</main></body></html>\n'
            % (e(tid), CSS, "".join(out)))


