#!/usr/bin/env python3
"""AISEF ui_moodboard (R-06, 0.20): prancha de referencias, especime dos tokens e esbocos da tela, para o usuario
escolher ANTES do codigo.

    python -I ui_moodboard.py build   --project . --project-level           (entrevista visual: referencias + especime)
    python -I ui_moodboard.py build   --project . --task T-012              (fatia: + variantes de esboco)
    python -I ui_moodboard.py request --project . --task T-012              (pedido ui_sketch: cada variante e uma opcao)

As variantes sao HTML estatico feito pelo frontend na fase "sketch", com os tokens, em
.aisef/reports/ui/<T>/sketch/variants/<nome>.html (de 2 a 3, cada uma com um <title> que diz a ideia). A prancha
(sketch/index.html, ou .aisef/design/moodboard.html no nivel do projeto) abre offline: referencias com o porque,
o especime (botao, campo, tabela, cartao, estado vazio, pilula) pintado com os tokens em cada tema, e as variantes.
O usuario escolhe uma (select_option no Approval Center); a escolha e o comentario vao para sketch/decision.json e
chegam ao executor em mandatory.ui.sketch. Sem escolha, a fatia page nao e entregue (UI-SKETCH-MISSING).
"""
import argparse
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_reference  # noqa: E402
from ui_probe_io import sha256  # noqa: E402


def aisef(project):
    return os.path.join(os.path.abspath(project), ".aisef")


def sketch_dir(project, tid):
    return os.path.join(aisef(project), "reports", "ui", tid, "sketch")


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def variants(project, tid):
    d = os.path.join(sketch_dir(project, tid), "variants")
    out = []
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if n.lower().endswith(".html"):
            p = os.path.join(d, n)
            with open(p, encoding="utf-8", errors="replace") as fh:
                m = re.search(r"<title>(.*?)</title>", fh.read(), re.I | re.S)
            out.append({"id": re.sub(r"[^A-Za-z0-9._-]", "-", n[:-5]), "file": "variants/" + n, "sha256": sha256(p),
                        "title": html.unescape(m.group(1).strip()) if m else n[:-5]})
    return out


def decision(project, tid):
    return _load(os.path.join(sketch_dir(project, tid), "decision.json"))


# ---------------------------------------------------------------------------- HTML
CSS = """*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;background:#f6f6f4;color:#1d1f23}
@media (prefers-color-scheme:dark){body{background:#121418;color:#e8e9ec}}
main{max-width:1240px;margin:0 auto;padding:24px 16px 64px}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 12px}
.sub{opacity:.75;margin:0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px}
figure{margin:0;border:1px solid #8884;border-radius:10px;padding:12px;min-width:0}figure img{display:block;max-width:100%;height:auto;border-radius:6px}
figcaption{margin-top:8px;overflow-wrap:anywhere}iframe{width:100%;height:520px;border:1px solid #8884;border-radius:8px;background:#fff}
.spec{border-radius:12px;padding:20px;display:grid;gap:14px;min-width:0}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.note{border-left:4px solid #b45309;padding:8px 12px}a:focus-visible{outline:3px solid #1d4ed8;outline-offset:2px}"""


def _ref_section(project, tid, outdir):
    blocks, e = [], html.escape
    for scope, label in [(None, "do projeto")] + ([(tid, "desta tela")] if tid else []):
        base = os.path.relpath(ui_reference.ref_dir(project, scope), outdir).replace(os.sep, "/")
        for r in ui_reference.load(project, scope)["references"]:
            shot = next((x for x in r["shots"] if x.get("width") in (1440, None)), r["shots"][0] if r["shots"] else None)
            img = '<img src="%s/%s" alt="referencia %s" loading="lazy">' % (e(base), e(shot["path"]), e(r["name"])) if shot else ""
            link = '<br><a href="%s">%s</a>' % (e(r["url"]), e(r["url"])) if r.get("url") else ""
            blocks.append("<figure>%s<figcaption><strong>%s</strong> (%s)<br>%s%s</figcaption></figure>"
                          % (img, e(r["name"]), label, e(r["why"]), link))
    return ('<div class="grid">%s</div>' % "".join(blocks)) if blocks else         '<p class="note">Nenhuma referência capturada. Pergunte ao usuário (entrevista visual) e capture com ui_reference.py add.</p>'


def _specimen(tokens):
    """Botao, campo, tabela, cartao, estado vazio e pilula pintados com os tokens, em cada tema (ou nas cores 0.1)."""
    e = html.escape
    themes = tokens.get("themes") or {"tokens": {"bg": "#ffffff", "surface": "#ffffff", "fg": "#111111", "muted": "#555555",
                                                 "border": "#dddddd", "accent": next(iter((tokens.get("colors") or {"a": "#1d4ed8"}).values())),
                                                 "on-accent": "#ffffff", "danger": "#b91c1c"}}
    fam = (tokens.get("typography") or {}).get("families", {})
    body = fam.get("body") or next(iter(fam.values()), "system-ui")
    mono = fam.get("mono") or "ui-monospace"
    sc = (tokens.get("typography") or {}).get("scale", {})
    big = sc.get("2xl") or sc.get("xl") or "1.5rem"
    rad = (tokens.get("radius") or {}).get("md") or "6px"
    out = []
    for name, t in themes.items():
        g = lambda k, d="#888888": t.get(k, d)  # noqa: E731
        out.append(
            '<section class="spec" aria-label="especime tema %s" style="background:%s;color:%s;font-family:%s,system-ui">'
            '<div style="font-size:%s;font-weight:600">Título da página</div>'
            '<p style="margin:0;color:%s">Texto de apoio no tom da voz do produto. Tema %s.</p>'
            '<div class="row"><span style="background:%s;color:%s;padding:8px 16px;border-radius:%s;font-weight:500">Ação principal</span>'
            '<span style="border:1px solid %s;padding:8px 16px;border-radius:%s">Secundária</span>'
            '<span style="color:%s;border:1px solid %s;padding:8px 16px;border-radius:%s">Recusar</span>'
            '<span style="background:%s;color:%s;padding:0 10px;border-radius:999px;font-size:.75rem">pendente</span></div>'
            '<div style="background:%s;border:1px solid %s;border-radius:%s;padding:12px">Campo de texto</div>'
            '<div style="background:%s;border:1px solid %s;border-radius:%s;padding:12px"><strong>Cartão</strong>'
            '<div style="font-family:%s,ui-monospace;font-size:.8125rem;color:%s">2026-12-03 14:32 · nota 92</div></div>'
            '<div style="border:1px dashed %s;border-radius:%s;padding:16px;color:%s">Estado vazio: o motivo e o próximo passo.</div>'
            '</section>'
            % (e(name), g("bg"), g("fg"), e(body), e(big), g("muted"), e(name), g("accent"), g("on-accent"), rad, g("border"), rad,
               g("danger"), g("danger"), rad, g("surface-2", g("surface")), g("muted"), g("surface"), g("border"), rad, g("surface"),
               g("border"), rad, e(mono), g("muted"), g("border"), rad, g("muted")))
    return '<div class="grid">%s</div>' % "".join(out)


def build(project, tid=None):
    tokens = _load(os.path.join(aisef(project), "design", "tokens.json"), {}) or {}
    out_path = os.path.join(sketch_dir(project, tid), "index.html") if tid else os.path.join(aisef(project), "design", "moodboard.html")
    outdir = os.path.dirname(out_path)
    os.makedirs(outdir, exist_ok=True)
    e, d = html.escape, tokens.get("direction") or {}
    parts = ["<h1>%s</h1><p class=\"sub\">Escolha antes do código: a tela segue a referência e os tokens.</p>"
             % ("Esboços de %s" % e(tid) if tid else "Prancha de referências do projeto")]
    if d:
        parts.append("<p>Direção: <strong>%s</strong> · densidade %s · voz: %s</p>%s"
                     % (e(", ".join(d.get("adjectives", []))), e(d.get("density", "")), e((d.get("voice") or {}).get("tone", "")),
                        "".join('<p class="note">Evitar: %s</p>' % e(a) for a in d.get("anti_references", []))))
    parts.append("<h2>Referências</h2>" + _ref_section(project, tid, outdir))
    parts.append("<h2>Os tokens aplicados</h2>" + _specimen(tokens))
    vs = variants(project, tid) if tid else []
    if tid:
        parts.append("<h2>Variantes de esboço</h2>")
        parts.append("".join('<section aria-label="variante %s"><h3>%s · %s</h3><iframe title="variante %s" src="%s" sandbox></iframe>'
                             '<p><a href="%s">Abrir em tela cheia</a></p></section>' % (e(v["id"]), e(v["id"]), e(v["title"]), e(v["id"]),
                                                                                       e(v["file"]), e(v["file"])) for v in vs)
                     or '<p class="note">Nenhuma variante em sketch/variants/: o frontend faz de 2 a 3 antes do pedido.</p>')
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
                 'initial-scale=1"><title>%s</title><style>%s</style></head><body><main>%s</main></body></html>\n'
                 % ("Esboços %s" % e(tid) if tid else "Prancha de referências", CSS, "".join(parts)))
    return out_path, vs


# ---------------------------------------------------------------------------- Approval Center
def request(project, tid):
    import aisef_project as ap
    path, vs = build(project, tid)
    if len(vs) < 2:
        raise SystemExit("%s: faca de 2 a 3 variantes em %s antes de pedir a escolha" % (tid, os.path.join(sketch_dir(project, tid), "variants")))
    task = _load(os.path.join(aisef(project), "contracts", "tasks", tid + ".json"))
    cfg = ap.load_config(project)
    n = 1
    while os.path.exists(os.path.join(aisef(project), "approvals", "UIS-%s-%d.json" % (tid, n))):
        n += 1
    rel = os.path.relpath(path, os.path.abspath(project)).replace(os.sep, "/")
    draft = {"schema_version": "0.1.0", "request_id": "UIS-%s-%d" % (tid, n), "request_type": "ui_sketch", "status": "pending",
             "title": "Escolha o esboco de %s" % tid,
             "summary": "Abra %s: referencias, os tokens aplicados e %d variantes da tela. Escolha uma (e comente o que mudar); "
                        "o codigo so comeca depois da escolha." % (rel, len(vs)),
             "requested_by": {"type": "orchestrator", "id": "orchestrator"}, "project_id": cfg["project_id"],
             "feature_id": task["feature_id"], "task_id": tid, "created_at": ap.now_iso(), "expires_at": ap.iso_in(days=30),
             "options": [{"option_id": v["id"], "label": v["title"][:80], "description": "variante %s (%s, sha256 %s)" % (v["id"], v["file"], v["sha256"][:12]),
                          "impacts": [], "risks": []} for v in vs],
             "presented": {"impact": "Define a cara da tela de %s antes de construir" % tid, "evidence_ids": []},
             "risk": {"level": "low", "items": []}, "blocks": {"blocked_task_ids": [tid], "independent_work_continues": True},
             "policy_version": "0.1.0", "audit": {"requested_event_ref": "events/pending"}}
    tmp = os.path.join(sketch_dir(project, tid), "request-draft.json")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(draft, fh, ensure_ascii=False)
    try:
        req, _ = ap.request(project, tmp)
    finally:
        os.remove(tmp)
    return req


def on_decision(project, req):
    """Chamado pelo decide: a variante escolhida (e o comentario) vai para sketch/decision.json."""
    dec = req.get("decision") or {}
    if req.get("status") != "approved" or not dec.get("selected_option_id"):
        return
    tid = req["task_id"]
    v = next((x for x in variants(project, tid) if x["id"] == dec["selected_option_id"]), None)
    rec = {"request_id": req["request_id"], "variant": dec["selected_option_id"], "file": v and v["file"],
           "sha256": v and v["sha256"], "note": dec.get("note") or "", "decided_at": dec.get("decided_at")}
    with open(os.path.join(sketch_dir(project, tid), "decision.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main(argv=None):
    ap_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument("command", choices=["build", "request"])
    ap_.add_argument("--project", default=".")
    ap_.add_argument("--task")
    ap_.add_argument("--project-level", action="store_true")
    a = ap_.parse_args(argv)
    if not (a.task or a.project_level):
        ap_.error("diga --task <T> ou --project-level")
    if a.command == "build":
        path, vs = build(a.project, None if a.project_level else a.task)
        print("prancha: %s (%d variante(s))" % (path, len(vs)))
    else:
        if not a.task:
            ap_.error("request precisa de --task")
        req = request(a.project, a.task)
        print("pedido %s pendente: mostre a prancha ao usuario e registre a escolha (select_option)" % req["request_id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
