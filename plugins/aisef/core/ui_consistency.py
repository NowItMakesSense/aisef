#!/usr/bin/env python3
"""AISEF ui_consistency (R-14, 0.20): as telas de um projeto parecem um produto so.

    python -I ui_consistency.py board --project . --feature FEAT-012     (todas as rotas da feature lado a lado)
    python -I ui_consistency.py duplicates --project . --task T-030       (componente novo que ja existe)

- **Prancha da feature** (.aisef/reports/ui/feature-<F>/index.html): as capturas da sonda de cada fatia de UI da
  feature, por rota e largura, para o design-critic julgar consistencia e para o aceite.
- **Base aprovada** (.aisef/design/baseline/): quando o usuario aprova a previa, as capturas do depois viram a base
  daquela rota (record_baseline, chamado pelo ui_preview). A previa de outra fatia que mexe na mesma rota mostra a base.
- **Componente duplicado** (DESIGN-COMPONENT-DUPLICATE, aviso): arquivo novo da fatia com o mesmo nome de um
  componente que ja existe em outro arquivo de UI do projeto. Reuse antes de criar.
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ui_probe_io import sha256  # noqa: E402

WIDTHS = (375, 768, 1440)


def _aisef(project):
    return os.path.join(os.path.abspath(project), ".aisef")


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


# ---------------------------------------------------------------------------- base aprovada
def baseline_dir(project):
    return os.path.join(_aisef(project), "design", "baseline")


def record_baseline(project, tid):
    """As capturas do depois da previa aprovada viram a base de cada rota (com hash e a fatia de origem)."""
    pdir = os.path.join(_aisef(project), "reports", "ui", tid, "preview")
    man = _load(os.path.join(pdir, "manifest.json"))
    if not man:
        return []
    bdir = baseline_dir(project)
    os.makedirs(bdir, exist_ok=True)
    index = _load(os.path.join(bdir, "manifest.json"), {}) or {}
    done = []
    for r in man.get("rows") or []:
        if not r.get("after"):
            continue
        name = "%s-w%d.png" % (re.sub(r"[^A-Za-z0-9._-]", "-", r["route"]), r["width"])
        shutil.copyfile(os.path.join(pdir, r["after"]), os.path.join(bdir, name))
        index[name] = {"route": r["route"], "width": r["width"], "task_id": tid, "sha256": sha256(os.path.join(bdir, name))}
        done.append(name)
    with open(os.path.join(bdir, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return done


def baseline_for(project, route, width, exclude_task=None):
    """Captura base aprovada da rota (de outra fatia), ou None."""
    bdir = baseline_dir(project)
    for name, b in (_load(os.path.join(bdir, "manifest.json"), {}) or {}).items():
        if b["route"] == route and b["width"] == width and b["task_id"] != exclude_task and os.path.isfile(os.path.join(bdir, name)):
            return dict(b, path=os.path.join(bdir, name))
    return None


# ---------------------------------------------------------------------------- prancha da feature
def board(project, feature):
    root = _aisef(project)
    tasks = []
    for p in sorted(glob.glob(os.path.join(root, "contracts", "tasks", "*.json"))):
        t = _load(p, {}) or {}
        if t.get("feature_id") == feature and os.path.isfile(os.path.join(root, "reports", "ui", t.get("task_id", ""), "probe", "report.json")):
            tasks.append(t)
    out_dir = os.path.join(root, "reports", "ui", "feature-" + feature)
    os.makedirs(out_dir, exist_ok=True)
    e, rows = html.escape, []
    for t in tasks:
        tid = t["task_id"]
        rep = _load(os.path.join(root, "reports", "ui", tid, "probe", "report.json"), {})
        for r in rep.get("routes") or []:
            cells = []
            for w in WIDTHS:
                s = next((x for x in rep.get("shots", []) if x.get("route") == r["name"] and str(x.get("width")) == str(w)), None)
                src = os.path.relpath(os.path.join(root, "reports", "ui", tid, "probe", s["path"]), out_dir).replace(os.sep, "/") if s else None
                cells.append('<figure><figcaption>%d px</figcaption>%s</figure>'
                             % (w, '<img src="%s" alt="%s em %d px" loading="lazy">' % (e(src), e(r["name"]), w) if src else "<p>sem captura</p>"))
            rows.append('<section><h2>%s · %s <small>(%s)</small></h2><div class="row">%s</div></section>'
                        % (e(r["name"]), e(tid), e(t.get("title") or ""), "".join(cells)))
    css = ("*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,sans-serif;background:#f6f6f4;color:#1d1f23}"
           "@media (prefers-color-scheme:dark){body{background:#121418;color:#e8e9ec}}main{max-width:1400px;margin:0 auto;padding:24px 16px}"
           ".row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px}figure{margin:0;min-width:0}"
           "img{max-width:100%;height:auto;border:1px solid #8884;border-radius:6px}h2{font-size:16px;margin:28px 0 10px}")
    path = os.path.join(out_dir, "index.html")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
                 'initial-scale=1"><title>Telas de %s</title><style>%s</style></head><body><main><h1>Telas de %s</h1>'
                 '<p>Todas as rotas da feature lado a lado: o mesmo produto em cada tela?</p>%s</main></body></html>\n'
                 % (e(feature), css, e(feature), "".join(rows) or "<p>Nenhuma fatia de UI com sonda nesta feature.</p>"))
    return path, len(rows)


# ---------------------------------------------------------------------------- componente duplicado
def _norm(name):
    base = os.path.splitext(os.path.basename(name))[0]
    base = re.sub(r"\.(module|styles?|component|test|spec|stories)$", "", base, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", base.lower())


def duplicates(project, new_files):
    """[(novo, existente)] para arquivo novo de UI cujo nome normalizado ja existe em outro arquivo de UI."""
    from design_check import UI_EXT, ui_files
    exts = tuple(x for x in UI_EXT if x not in (".css", ".scss", ".sass", ".less", ".html", ".htm")) + (".ts", ".js")
    new = [f for f in new_files if f.lower().endswith(exts)]
    if not new:
        return []
    existing = {}
    for rel in ui_files(os.path.abspath(project), [], []) + [f for f in _code_files(project) if f.lower().endswith((".ts", ".js"))]:
        existing.setdefault(_norm(rel), []).append(rel)
    out = []
    for f in new:
        others = [x for x in existing.get(_norm(f), []) if x.replace("\\", "/") != f.replace("\\", "/")]
        if others and _norm(f) not in ("index", "app", "main", "page", "layout", "types", "utils"):
            out.append((f, others[0]))
    return out


def _code_files(project):
    from design_check import SKIP_DIRS
    out = []
    for dp, dn, fn in os.walk(os.path.abspath(project)):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        out += [os.path.relpath(os.path.join(dp, f), os.path.abspath(project)).replace("\\", "/") for f in fn]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["board", "duplicates"])
    ap.add_argument("--project", default=".")
    ap.add_argument("--feature")
    ap.add_argument("--task")
    a = ap.parse_args(argv)
    if a.command == "board":
        if not a.feature:
            ap.error("--feature e obrigatorio")
        path, n = board(a.project, a.feature)
        print("prancha da feature: %s (%d rota(s))" % (path, n))
        return 0
    if not a.task:
        ap.error("--task e obrigatorio")
    man = _load(os.path.join(_aisef(a.project), "reports", "ui", a.task, "preview", "manifest.json"), {}) or {}
    dup = duplicates(a.project, [f["path"] for f in man.get("changed") or [] if f.get("new")])
    for f, o in dup:
        print("%s parece duplicar %s: reuse o componente do inventario" % (f, o))
    print("%d possivel(is) duplicado(s)" % len(dup))
    return 1 if dup else 0


if __name__ == "__main__":
    sys.exit(main())
