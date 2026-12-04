#!/usr/bin/env python3
"""AISEF build_atlas (N-02): o atlas do projeto, um HTML unico e offline com o contexto inteiro, para ler e imprimir.

    python -I build_atlas.py build --project . [--out docs/atlas/index.html]
    python -I build_atlas.py notes --project .      (features sem nota ou com nota velha, em JSON, para o doc-updater)

Junta, sem modelo e sem rede:
- Visao: o discovery, a arquitetura adotada e os ADRs;
- Por feature: o que faz para o usuario (nota em .aisef/atlas/notes/FEAT-x.md, escrita pelo doc-updater; sem nota, o
  objetivo do Feature Contract), requisitos, historias, regras, criterios, fatias com estado e os arquivos que cada uma
  tocou (pelos Execution Reports), blueprint (componentes, dados, ameacas) e riscos;
- Dominio (.aisef/domain/*.md), quando existe, e o mapa do codigo (pasta -> features que a criaram ou mudaram);
- Busca no proprio HTML.
Nota velha: o cabecalho `<!-- atlas-hash: <sha> -->` guarda o hash dos arquivos da feature quando a nota foi escrita;
se o codigo mudou depois, a nota sai marcada para refazer. Segredos passam pela mesma mascara do painel, e nada do log
bruto entra. Saida padrao em docs/atlas/index.html (para versionar); --out .aisef/atlas/index.html para nao versionar.
"""
import argparse
import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TEMPLATE = os.path.join(HERE, "atlas.html")
HASH_RX = re.compile(r"<!--\s*atlas-hash:\s*([0-9a-f]{16,64})\s*-->")
STATUS = {"completed": "concluída", "validated": "validada", "executed": "executada", "in_progress": "em andamento",
          "ready": "pronta", "draft": "rascunho", "blocked": "bloqueada", "cancelled": "cancelada", "closed": "encerrada",
          "awaiting_acceptance": "aguardando aceite", "in_execution": "em execução", "approved_for_execution": "aprovada",
          "awaiting_plan_approval": "plano aguardando aprovação", "planning": "planejando", "discovery": "descoberta"}


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


_REDACTED = [0]


def _redact(obj):
    """Mascara de segredo do painel, aplicada na fonte (texto e contratos), nunca no HTML pronto."""
    import panel_mermaid
    return panel_mermaid.redact_tree(obj, _REDACTED)


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return _redact(fh.read())
    except OSError:
        return None


def aisef_dir(project):
    inner = os.path.join(project, ".aisef")
    return inner if os.path.isdir(inner) else project


def load(project):
    """Contratos, relatorios e blueprints validos o bastante para ler (o check valida; o atlas so le)."""
    a = aisef_dir(project)
    docs = {}
    for kind, pat, key in (("features", "contracts/features/*.json", "feature_id"), ("tasks", "contracts/tasks/*.json", "task_id"),
                           ("blueprints", "blueprints/*.json", "blueprint_id"), ("reports", "reports/*.json", "report_id")):
        docs[kind] = [_redact(d) for d in (_load(p) for p in sorted(glob.glob(os.path.join(a, pat)))) if isinstance(d, dict) and d.get(key)]
    return a, docs


def report_files(reports, tid):
    out = set()
    for r in reports:
        if r.get("task_id") != tid:
            continue
        for kind in ("created", "modified", "deleted"):
            for fe in ((r.get("files") or {}).get(kind) or []):
                p = fe.get("path") if isinstance(fe, dict) else fe
                if p:
                    out.add(p.replace("\\", "/"))
    return sorted(out)


def feature_files(docs, fid):
    tids = [t["task_id"] for t in docs["tasks"] if t.get("feature_id") == fid]
    return sorted({f for tid in tids for f in report_files(docs["reports"], tid)})


def files_hash(root, files):
    """Hash do conteudo atual dos arquivos da feature (arquivo apagado conta pelo nome)."""
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode("utf-8") + b"\0")
        try:
            with open(os.path.join(root, f), "rb") as fh:
                h.update(hashlib.sha256(fh.read()).digest())
        except OSError:
            h.update(b"(ausente)")
    return h.hexdigest()[:32]


def note_state(project, a, docs, fid):
    """(texto da nota sem o cabecalho, estado): ok, missing ou stale (codigo mudou depois da nota)."""
    text = _read(os.path.join(a, "atlas", "notes", fid + ".md"))
    if text is None:
        return None, "missing"
    m = HASH_RX.search(text)
    files = feature_files(docs, fid)
    stale = bool(files) and (not m or m.group(1) != files_hash(project, files))
    return HASH_RX.sub("", text).strip(), "stale" if stale else "ok"


def notes_todo(project):
    a, docs = load(project)
    out = []
    for f in docs["features"]:
        fid = f["feature_id"]
        _, st = note_state(project, a, docs, fid)
        if st != "ok":
            files = feature_files(docs, fid)
            out.append({"feature_id": fid, "title": f.get("title"), "reason": st, "files": files,
                        "note": ".aisef/atlas/notes/%s.md" % fid, "header": "<!-- atlas-hash: %s -->" % files_hash(project, files)})
    return out


# ---------------------------------------------------------------------------- Markdown minimo (discovery, notas, dominio)
def _inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", s)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (
        m.group(2) if re.match(r"^(https?:|#|\.|/|[\w-]+[/.])", m.group(2)) else "#", m.group(1)), s)


def _table(rows):
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    body = [r for r in cells[1:] if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in r)]
    head = "".join("<th>%s</th>" % _inline(c) for c in cells[0])
    trs = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % _inline(c) for c in r) for r in body)
    return '<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (head, trs)


def md(text, shift=2):
    """Markdown para HTML com escape: titulos (rebaixados), listas, citacoes, codigo cercado e paragrafos."""
    out, para, lst, code, table = [], [], None, None, []

    def flush():
        nonlocal para, lst, table
        if table:
            out.append(_table(table))
            table = []
        if para:
            out.append("<p>%s</p>" % _inline(" ".join(para)))
            para = []
        if lst:
            out.append("</%s>" % lst)
            lst = None
    for line in (text or "").splitlines():
        if code is not None:
            if line.strip().startswith("```"):
                out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code)))
                code = None
            else:
                code.append(line)
            continue
        if line.strip().startswith("```"):
            flush()
            code = []
            continue
        if line.strip().startswith("|"):
            if para or lst:
                flush()
            table.append(line.strip())
            continue
        if table:
            flush()
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        li = re.match(r"^\s*(?:[-*]|(\d+)[.)])\s+(.*)$", line)
        if m:
            flush()
            n = min(6, len(m.group(1)) + shift)
            out.append("<h%d>%s</h%d>" % (n, _inline(m.group(2).strip("# ")), n))
        elif li:
            if para:
                out.append("<p>%s</p>" % _inline(" ".join(para)))
                para = []
            kind = "ol" if li.group(1) else "ul"
            if lst != kind:
                if lst:
                    out.append("</%s>" % lst)
                out.append("<%s>" % kind)
                lst = kind
            out.append("<li>%s</li>" % _inline(li.group(2)))
        elif line.startswith(">"):
            flush()
            out.append("<blockquote>%s</blockquote>" % _inline(line.lstrip("> ")))
        elif not line.strip():
            flush()
        else:
            if lst:
                flush()
            para.append(line.strip())
    if code is not None:
        out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code)))
    flush()
    return "\n".join(out)


# ---------------------------------------------------------------------------- secoes
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731


def _chip(status):
    return '<span class="chip st-%s">%s</span>' % (E(status), E(STATUS.get(status, status or "—")))


def _list(items, fmt):
    items = [i for i in items or [] if i]
    return "<ul>%s</ul>" % "".join("<li>%s</li>" % fmt(i) for i in items) if items else ""


def _section(sid, title, body, level=2, extra=""):
    return '<section id="%s" class="sec"%s><h%d>%s</h%d>%s</section>' % (E(sid), extra, level, E(title), level, body)


def vision(project, a):
    parts = []
    disc = _read(os.path.join(a, "discovery.md"))
    if disc:
        parts.append('<div class="prose">%s</div>' % md(disc))
    arch = _load(os.path.join(a, "architecture.json"))
    if isinstance(arch, dict):
        styles = (arch.get("approved") or {}).get("styles") or [s.get("id") for s in arch.get("styles", []) if s.get("confidence", 0) >= 0.5]
        if styles:
            parts.append("<h3>Arquitetura</h3><p>%s %s</p>" % (
                "Estilo adotado:" if (arch.get("approved") or {}).get("styles") else "Estilo detectado (ainda não adotado):",
                ", ".join("<strong>%s</strong>" % E(s) for s in styles)))
    adrs = []
    for d in ("docs/adr", "docs/adrs", "docs/decisions"):
        for p in sorted(glob.glob(os.path.join(project, d, "*.md"))):
            if os.path.basename(p).lower() == "readme.md":
                continue
            first = next((l for l in (_read(p) or "").splitlines() if l.startswith("#")), os.path.basename(p))
            adrs.append((os.path.relpath(p, project).replace(os.sep, "/"), first.lstrip("# ").strip()))
    if adrs:
        parts.append("<h3>Decisões (ADRs)</h3>" + _list(adrs, lambda x: '<a href="%s">%s</a>' % (E(_rel_link(x[0])), E(x[1]))))
    return _section("visao", "Visão do projeto", "".join(parts) or '<p class="muted">Sem discovery registrado.</p>')


_OUT_DIR = [None, None]


def _rel_link(path):
    """Link do atlas para um arquivo do repositorio, relativo a pasta de saida."""
    return os.path.relpath(os.path.join(_OUT_DIR[1], path), _OUT_DIR[0]).replace(os.sep, "/") if _OUT_DIR[0] else path


def feature(project, a, docs, f):
    fid = f["feature_id"]
    note, st = note_state(project, a, docs, fid)
    spec = f.get("spec") or {}
    bps = [b for b in docs["blueprints"] if b.get("feature_id") == fid]
    tasks = [t for t in docs["tasks"] if t.get("feature_id") == fid]
    head = "<p class=\"meta\">%s %s</p>" % (_chip((f.get("state") or {}).get("status")), E(fid))
    if note:
        what = '<div class="prose">%s</div>' % md(note, 3)
        if st == "stale":
            what = '<p class="warn">O código desta feature mudou depois desta nota: ela precisa ser refeita.</p>' + what
    else:
        what = "<p>%s</p>%s" % (E(f.get("objective")), "<p class=\"muted\">%s</p>" % E(f.get("problem")) if f.get("problem") else "")
    body = [head, "<h3>O que faz para o usuário</h3>", what]
    reqs = [r for r in f.get("requirements") or [] if r.get("status") != "superseded"]
    if reqs:
        body.append("<h3>Requisitos</h3>" + _list(reqs, lambda r: "<code>%s</code> %s" % (E(r.get("id")), E(r.get("statement")))))
    if spec.get("user_stories"):
        body.append("<h3>Histórias</h3>" + _list(spec["user_stories"], E))
    rules = f.get("business_rules") or []
    if rules:
        body.append("<h3>Regras de negócio</h3>" + _list(rules, lambda r: "<code>%s</code> %s" % (
            E(r.get("id")), E(r.get("statement") or r.get("text") or r.get("description"))) if isinstance(r, dict) else E(r)))
    if f.get("acceptance_criteria"):
        body.append("<h3>Critérios de aceite</h3>" + _list(f["acceptance_criteria"], lambda c: "<code>%s</code> %s" % (E(c.get("id")), E(c.get("description")))))
    if tasks:
        rows = []
        for t in tasks:
            files = report_files(docs["reports"], t["task_id"])
            rows.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td class=\"files\">%s</td></tr>" % (
                E(t["task_id"]), E(t.get("title")), _chip((t.get("state") or {}).get("status")),
                " ".join("<code>%s</code>" % E(x) for x in files[:30]) + (" +%d" % (len(files) - 30) if len(files) > 30 else "")))
        body.append('<h3>Fatias</h3><div class="tw"><table><thead><tr><th>Fatia</th><th>O que entrega</th><th>Estado</th>'
                    '<th>Arquivos tocados</th></tr></thead><tbody>%s</tbody></table></div>' % "".join(rows))
    for b in bps:
        comp = (b.get("architecture") or {}).get("components") or []
        ents = (b.get("database") or {}).get("entities") or []
        thr = (b.get("security") or {}).get("threats") or []
        body.append("<h3>Desenho técnico (%s)</h3>%s" % (E(b.get("blueprint_id")), "<p>%s</p>" % E(b.get("summary")) if b.get("summary") else ""))
        if comp:
            body.append("<h4>Componentes</h4>" + _list(comp, lambda c: "<strong>%s</strong>: %s" % (E(c.get("name")), E(c.get("responsibility")))))
        if ents:
            body.append("<h4>Dados</h4>" + _list(ents, lambda e: "<strong>%s</strong> (%s): %s" % (
                E(e.get("name")), E(e.get("data_class")), E(", ".join(x.get("name", "") for x in e.get("fields") or [])))))
        if thr:
            body.append("<h4>Ameaças e mitigação</h4>" + _list(thr, lambda t: "%s <em>(%s)</em> → %s" % (E(t.get("description")), E(t.get("severity")), E(t.get("mitigation")))))
    if f.get("risks"):
        body.append("<h3>Riscos</h3>" + _list(f["risks"], lambda r: "%s <em>(%s)</em>%s" % (
            E(r.get("description")), E(r.get("severity")), " → " + E(r.get("mitigation")) if r.get("mitigation") else "")))
    return _section("f-" + fid, "%s · %s" % (fid, f.get("title") or ""), "".join(body), extra=' data-note="%s"' % st)


def domain(a):
    parts = []
    for p in sorted(glob.glob(os.path.join(a, "domain", "*.md"))):
        parts.append('<div class="prose">%s</div>' % md(_read(p) or "", 2))
    return _section("dominio", "Domínio: glossário e regras", "".join(parts)) if parts else ""


def code_map(docs):
    by_dir = {}
    for f in docs["features"]:
        for p in feature_files(docs, f["feature_id"]):
            d = "/".join(p.split("/")[:2]) if "/" in p else "(raiz)"
            by_dir.setdefault(d, set()).add(f["feature_id"])
    if not by_dir:
        return ""
    rows = "".join("<tr><td><code>%s</code></td><td>%s</td></tr>" % (E(d), " ".join('<a href="#f-%s">%s</a>' % (E(x), E(x)) for x in sorted(fs)))
                   for d, fs in sorted(by_dir.items()))
    return _section("codigo", "Mapa do código", '<p class="muted">Pasta → features que a criaram ou mudaram (pelos relatórios de execução).</p>'
                    '<div class="tw"><table><thead><tr><th>Pasta</th><th>Features</th></tr></thead><tbody>%s</tbody></table></div>' % rows)


def build(project, out, now=None):
    project = os.path.abspath(project)
    _REDACTED[0] = 0
    out = os.path.abspath(out)
    _OUT_DIR[0], _OUT_DIR[1] = os.path.dirname(out), project
    a, docs = load(project)
    feats = sorted(docs["features"], key=lambda f: f["feature_id"])
    secs = [vision(project, a)] + [feature(project, a, docs, f) for f in feats] + [domain(a), code_map(docs)]
    toc = ['<a href="#visao">Visão do projeto</a>'] + ['<a href="#f-%s"><code>%s</code> %s</a>' % (E(f["feature_id"]), E(f["feature_id"]), E(f.get("title")))
                                                        for f in feats]
    toc += ['<a href="#dominio">Domínio</a>'] if secs[-2] else []
    toc += ['<a href="#codigo">Mapa do código</a>'] if secs[-1] else []
    content = "".join(s for s in secs if s)
    counter = _REDACTED
    name = os.path.basename(project)
    now = now or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    with open(TEMPLATE, encoding="utf-8") as fh:
        page = fh.read()
    stale = sum(1 for f in feats if note_state(project, a, docs, f["feature_id"])[1] == "stale")
    page = (page.replace("{{TITLE}}", E(name)).replace("{{TOC}}", "\n".join(toc)).replace("{{CONTENT}}", content)
            .replace("{{META}}", E("gerado em %s · %d feature(s)%s%s" % (now.strftime("%d/%m/%Y %H:%M UTC"), len(feats),
                                   " · %d nota(s) para refazer" % stale if stale else "",
                                   " · %d trecho(s) com cara de segredo mascarado(s)" % counter[0] if counter[0] else ""))))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    return {"out": out, "features": len(feats), "stale_notes": stale, "redactions": counter[0]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("build", "notes"))
    ap.add_argument("--project", default=".")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if a.cmd == "notes":
        print(json.dumps(notes_todo(os.path.abspath(a.project)), ensure_ascii=False, indent=2))
        return 0
    r = build(a.project, a.out or os.path.join(a.project, "docs", "atlas", "index.html"))
    print("atlas: %s (%d features%s)" % (r["out"], r["features"], ", %d nota(s) para refazer" % r["stale_notes"] if r["stale_notes"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
