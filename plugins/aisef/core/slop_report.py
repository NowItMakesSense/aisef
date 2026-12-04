#!/usr/bin/env python3
"""AISEF slop_report (V-03): o projeto esta com cara de IA? Tres frentes, sem modelo, so lendo os arquivos.

    python -I slop_report.py --project .                      (texto, interface e codigo)
    python -I slop_report.py --project . --front text --paths README.md docs
    python -I slop_report.py --project . --json

- texto: README, docs, CHANGELOG e textos da UI (frases feitas, contraste 'nao e X, e Y', vitrine, travessoes);
- interface: CSS, Tailwind e marcacao (gradiente violeta, texto com gradiente, emoji no lugar de icone, lorem ipsum);
- codigo: comentario que narra, erro engolido, nome generico, TODO de esqueleto.
Padroes em slop-patterns.v0.1.json. Com o unslop instalado (~/.claude/skills/unslop), os scanners dele somam a frente
de texto. Nota de 0 a 10 por frente (10 = nada achado; frente sem arquivo = "nao medida", nunca 10), achados com
arquivo:linha e correcao, e a comparacao com a checagem anterior. So le: corrigir e outro passo, com o OK do usuario.
Relatorio em .aisef/reports/slop/SLOP-<data>.json (schema slop-report.schema.v0.1.json).
"""
import argparse
import datetime
import fnmatch
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATTERNS = os.path.join(HERE, "slop-patterns.v0.1.json")
FRONTS = ("text", "ui", "code")
SKIP_DIRS = {".git", "node_modules", ".aisef", "dist", "build", ".next", "out", "coverage", "vendor", "__pycache__",
             ".venv", "venv", "graphify-out", "fixtures"}
EXT = {"text": (".md", ".mdx", ".txt", ".rst"),
       "ui": (".css", ".scss", ".html", ".tsx", ".jsx", ".vue", ".svelte", ".astro"),
       "code": (".py", ".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".cs")}
MAX_FILES, MAX_BYTES = 2000, 400_000
# textos da UI entram na frente de texto: conteudo entre tags e strings de rotulo
UI_COPY = re.compile(r">\s*([^<>{}\n]{12,200}?)\s*<|(?:title|label|placeholder|aria-label|alt)=\"([^\"]{12,200})\"")


def load_patterns():
    with open(PATTERNS, encoding="utf-8") as fh:
        d = json.load(fh)
    return {f: [dict(p, rx=re.compile(p["regex"], re.I | re.M)) for p in d[f]] for f in FRONTS}


def files_for(project, front, paths=None):
    roots = [os.path.join(project, p) for p in paths] if paths else [project]
    out = []
    for root in roots:
        if os.path.isfile(root):
            if root.endswith(EXT[front]):
                out.append(root)
            continue
        for dirpath, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            for n in names:
                if n.endswith(EXT[front]) and not fnmatch.fnmatch(n, "*.min.*") and n != "CHANGELOG.md" or (front == "text" and n == "CHANGELOG.md"):
                    out.append(os.path.join(dirpath, n))
            if len(out) >= MAX_FILES:
                return out[:MAX_FILES]
    return out


def scan_text(text, pats, rel, out, limit=400):
    lines = 0
    for i, line in enumerate(text.splitlines(), 1):
        lines += 1
        for p in pats:
            if p.get("lang") not in (None, "*", "pt", "en"):
                continue
            if p["rx"].search(line) and len(out) < limit:
                out.append({"file": rel, "line": i, "pattern": p["id"], "weight": p["weight"], "message": p["message"],
                            "fix": p["fix"], "excerpt": line.strip()[:160]})
    return lines


def scan_front(project, front, pats, paths=None):
    found, lines, files = [], 0, 0
    for path in files_for(project, front, paths):
        try:
            if os.path.getsize(path) > MAX_BYTES:
                continue
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        rel = os.path.relpath(path, project).replace(os.sep, "/")
        files += 1
        if front == "code":   # multi-linha (except: pass) olha o arquivo inteiro
            for p in pats:
                for m in p["rx"].finditer(text):
                    if len(found) < 400:
                        ln = text.count("\n", 0, m.start()) + 1
                        found.append({"file": rel, "line": ln, "pattern": p["id"], "weight": p["weight"], "message": p["message"],
                                      "fix": p["fix"], "excerpt": text.splitlines()[ln - 1].strip()[:160] if text else ""})
            lines += text.count("\n") + 1
        else:
            lines += scan_text(text, pats, rel, found)
    return found, lines, files


def ui_copy(project, pats, paths=None):
    """Textos que o usuario le na tela (conteudo entre tags e rotulos): entram na frente de texto."""
    found, lines = [], 0
    for path in files_for(project, "ui", paths):
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        rel = os.path.relpath(path, project).replace(os.sep, "/")
        for m in UI_COPY.finditer(text):
            s = (m.group(1) or m.group(2) or "").strip()
            if s and re.search(r"[A-Za-zÀ-ú]{3,} [A-Za-zÀ-ú]{3,}", s):
                lines += 1
                ln = text.count("\n", 0, m.start()) + 1
                for p in pats:
                    if p["rx"].search(s) and not p["id"].startswith(("T-DASH", "T-BOLD", "T-EMOJI")):
                        found.append({"file": rel, "line": ln, "pattern": p["id"], "weight": p["weight"], "message": p["message"] + " (texto da tela)",
                                      "fix": p["fix"], "excerpt": s[:160]})
    return found, lines


def unslop_scan(paths, project=None):
    """Scanners do unslop (theclaymethod/unslop), quando instalado em ~/.claude/skills/unslop. Devolve (achados,
    instalado). banned_phrase_scan da as frases por linha; structure_scan, os habitos do documento inteiro (linha 1).
    Os dois saem em JSON; os outros scripts do unslop (rede, git) nunca rodam daqui."""
    base = os.path.join(os.path.expanduser("~"), ".claude", "skills", "unslop", "scripts")
    phrase, struct = os.path.join(base, "banned_phrase_scan.py"), os.path.join(base, "structure_scan.py")
    if not os.path.isfile(phrase):
        return [], False
    found = []
    for p in paths[:200]:
        rel = os.path.relpath(p, project).replace(os.sep, "/") if project else p
        for script, extra in ((phrase, []), (struct, ["--genre", "docs"])):
            if not os.path.isfile(script):
                continue
            try:
                r = subprocess.run([sys.executable, "-I", script, p] + extra, capture_output=True, timeout=30,
                                   text=True, encoding="utf-8", errors="replace")
                out = json.loads(r.stdout or "{}")
            except (OSError, subprocess.TimeoutExpired, ValueError):
                continue
            for v in out.get("violations") or []:
                found.append({"file": rel, "line": int(v.get("line_number") or 1), "weight": 2 if v.get("severity") == "hard" else 1,
                              "pattern": "UNSLOP-" + re.sub(r"[^A-Z0-9]+", "-", str(v.get("category") or "frase").upper()).strip("-"),
                              "message": "unslop: %s" % str(v.get("phrase") or v.get("category"))[:120],
                              "fix": str(v.get("suggestion") or "veja a skill unslop")[:160], "excerpt": str(v.get("context") or "")[:160]})
            for flag in out.get("flags") or []:
                f = flag if isinstance(flag, dict) else {"metric": str(flag)}
                name = f.get("metric") or "estrutura"
                found.append({"file": rel, "line": 1, "weight": 2 if f.get("severity") == "hard" else 1,
                              "pattern": "UNSLOP-" + re.sub(r"[^A-Z0-9]+", "-", str(name).upper()).strip("-"),
                              "message": "unslop: %s" % str(f.get("detail") or name)[:140],
                              "fix": str(f.get("suggestion") or "veja a skill unslop (cleanup)")[:160], "excerpt": ""})
    return found, True


def rendered(project):
    """Sinais de cara de template das telas renderizadas (campo visual dos relatorios da sonda), um por rota."""
    out, seen = [], set()
    for p in sorted(glob.glob(os.path.join(project, ".aisef", "reports", "ui", "*", "*", "report.json"))):
        try:
            with open(p, encoding="utf-8") as fh:
                rep = json.load(fh)
        except (OSError, ValueError):
            continue
        tid = os.path.basename(os.path.dirname(os.path.dirname(p)))
        for route, sigs in (rep.get("visual") or {}).items():
            for s in sigs:
                key = (route, s["pattern"])
                if key in seen:
                    continue
                seen.add(key)
                out.append({"file": "tela %s (%s)" % (route, tid), "line": 1, "pattern": s["pattern"], "weight": s.get("weight", 1),
                            "message": s["message"], "fix": s.get("fix", ""), "excerpt": "tela renderizada (sonda)"})
    return out


def score(found, lines):
    """10 = nada achado. Desconta pelo peso dos achados por 100 linhas. O mesmo padrao no mesmo arquivo conta no maximo
    3 vezes: uma lista inteira no mesmo estilo e um habito, nao vinte defeitos."""
    if not lines:
        return None
    seen = {}
    for f in found:
        k = (f["file"], f["pattern"])
        seen[k] = seen.get(k, 0) + 1
    weight = sum(min(n, 3) * next(f["weight"] for f in found if (f["file"], f["pattern"]) == k) for k, n in seen.items())
    density = weight * 100.0 / max(lines, 1)
    return round(max(0.0, 10.0 - 2.0 * density), 1)


def previous(out_dir, now_name):
    olds = sorted(p for p in glob.glob(os.path.join(out_dir, "SLOP-*.json")) if os.path.basename(p) != now_name)
    if not olds:
        return None
    try:
        with open(olds[-1], encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def run(project, fronts=FRONTS, paths=None, now=None, save=True):
    now = now or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    pats = load_patterns()
    res = {}
    for f in fronts:
        found, lines, files = scan_front(project, f, pats[f], paths)
        extra = {}
        if f == "text":
            cf, cl = ui_copy(project, pats["text"], paths)
            found, lines = found + cf, lines + cl
            uf, installed = unslop_scan(files_for(project, "text", paths), project)
            found += uf
            extra["unslop"] = "usado" if installed else "nao instalado: so os padroes do AISEF"
        res[f] = dict(score=score(found, lines), files=files, lines=lines, findings=found[:400],
                      by_pattern=_count(found), measured=bool(files), **extra)
        if f == "ui":   # R-15 (0.20): a tela renderizada, pelos sinais que a sonda coletou
            rf = rendered(project)
            found = found + rf
            res[f] = dict(res[f], score=score(found, max(lines, 100 * len(rf))) if (files or rf) else None, findings=found[:400],
                          by_pattern=_count(found), measured=bool(files or rf), rendered=len(rf))
        if f == "code":
            res[f]["deeper"] = "para comentario e simplificacao de verdade, delegue aos agentes comment-analyzer e code-simplifier (so leitura)"
    out_dir = os.path.join(project, ".aisef", "reports", "slop")
    name = "SLOP-%s.json" % now.strftime("%Y%m%dT%H%M%SZ")
    prev = previous(out_dir, name)
    trend = {}
    for f in fronts:
        old = ((prev or {}).get("fronts") or {}).get(f, {}).get("score")
        cur = res[f]["score"]
        trend[f] = None if old is None or cur is None else round(cur - old, 1)
    rep = {"schema_version": "0.1.0", "generated_at": now.isoformat(), "project": os.path.basename(os.path.abspath(project)),
           "fronts": res, "trend": trend, "previous": (prev or {}).get("generated_at"), "read_only": True}
    if save and os.path.isdir(os.path.join(project, ".aisef")):
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=2)
        rep["path"] = os.path.relpath(os.path.join(out_dir, name), project).replace(os.sep, "/")
    return rep


def latest(aisef_dir):
    """Resumo da ultima checagem para o painel (aba Historico): nota, achados e tendencia por frente. None sem relatorio."""
    olds = sorted(glob.glob(os.path.join(aisef_dir, "reports", "slop", "SLOP-*.json")))
    if not olds:
        return None
    try:
        with open(olds[-1], encoding="utf-8") as fh:
            rep = json.load(fh)
    except (OSError, ValueError):
        return None
    fronts = {f: {"score": r.get("score"), "findings": len(r.get("findings") or []), "trend": (rep.get("trend") or {}).get(f)}
              for f, r in (rep.get("fronts") or {}).items() if f in FRONTS}
    return {"generated_at": rep.get("generated_at", ""), "path": "reports/slop/" + os.path.basename(olds[-1]), "fronts": fronts}


def _count(found):
    c = {}
    for f in found:
        c[f["pattern"]] = c.get(f["pattern"], 0) + 1
    return dict(sorted(c.items(), key=lambda kv: -kv[1]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".")
    ap.add_argument("--front", choices=FRONTS, action="append")
    ap.add_argument("--paths", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-save", action="store_true", help="nao grava o relatorio em .aisef/reports/slop")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    rep = run(os.path.abspath(a.project), tuple(a.front or FRONTS), a.paths, save=not a.no_save)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0
    NAMES = {"text": "Texto", "ui": "Interface", "code": "Codigo"}
    for f, r in rep["fronts"].items():
        t = rep["trend"].get(f)
        print("%-10s %s  (%d arquivos, %d achados%s)" % (NAMES[f], "nao medida" if r["score"] is None else "%.1f/10" % r["score"],
                                                     r["files"], len(r["findings"]), "" if t is None else ", %+.1f desde a ultima" % t))
        for x in r["findings"][:8]:
            print("   %s:%d  %s  -> %s" % (x["file"], x["line"], x["message"], x["fix"]))
    if rep.get("path"):
        print("relatorio: %s" % rep["path"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
