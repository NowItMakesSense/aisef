#!/usr/bin/env python3
"""AISEF md_links (N-01): os links relativos e as ancoras do Markdown funcionam no GitHub? Sem rede, so a biblioteca padrao.

    python -I md_links.py --project .                  (todo .md do repositorio)
    python -I md_links.py --project . README.md docs   (so estes arquivos ou pastas)
    python -I md_links.py --project . --json

Confere `[texto](alvo)`, `![img](alvo)`, `[ref]: alvo` e `<img src>`/`<a href>` em HTML dentro do Markdown:
- arquivo ou pasta relativa que nao existe (o `/` inicial e a raiz do repositorio, como no GitHub);
- ancora (`#secao`) que nao existe no arquivo de destino, pelo slug do GitHub (minusculas, sem pontuacao, espaco vira
  hifen, titulos repetidos ganham -1, -2), mais os `id`/`name` explicitos em HTML;
- link para fora do repositorio (`../` alem da raiz).
Link externo (http, https, mailto) nao e seguido. Bloco de codigo e codigo inline ficam de fora. E a evidencia
deterministica do modo github do `doc-updater`. Sai 1 quando acha problema.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from urllib.parse import unquote

SKIP_DIRS = {".git", "node_modules", ".aisef", "dist", "build", ".next", "out", "coverage", "vendor", "__pycache__",
             ".venv", "venv", "graphify-out"}
INLINE = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'(][^)]*[\"')])?\s*\)")
REFDEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+[\"'(].*)?$")
HTML = re.compile(r"<(?:a|img)\b[^>]*?\b(?:href|src)\s*=\s*[\"']([^\"']+)[\"']", re.I)
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
EXPLICIT = re.compile(r"<[a-z][^>]*?\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.I)
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)


def strip_code(lines, inline=True):
    """Linhas sem bloco cercado (``` ou ~~~) e sem codigo inline: link dentro de codigo e exemplo, nao link."""
    out, fence = [], None
    for line in lines:
        m = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if m:
            mark = m.group(1)[0] * 3
            if fence is None:
                fence = mark
            elif mark == fence:
                fence = None
            out.append("")
            continue
        out.append("" if fence else re.sub(r"(`+)(?:(?!\1).)+\1", "", line) if inline else line)
    return out


def slug(text):
    """Slug de titulo do GitHub: tira marcacao, minusculas, remove pontuacao (fica letra, numero, _ e -), espaco vira -."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"<[^>]+>", "", t).replace("`", "")
    t = re.sub(r"(\*\*|__|\*|_(?=\W)|(?<=\W)_|~~)", "", t)
    out = []
    for ch in t.lower():
        cat = unicodedata.category(ch)
        if ch in " -" or ch == "_" or cat[0] in "LN" or cat == "Mn":
            out.append("-" if ch == " " else ch)
    return "".join(out)


_anchor_cache = {}


def anchors(path):
    if path in _anchor_cache:
        return _anchor_cache[path]
    seen, found = {}, set()
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            raw = fh.read().splitlines()
    except OSError:
        raw = []
    for line in strip_code(raw, inline=False):  # titulo com `codigo` entra no slug
        m = HEADING.match(line)
        if m:
            s = slug(m.group(2))
            n = seen.get(s, 0)
            seen[s] = n + 1
            found.add(s if n == 0 else "%s-%d" % (s, n))
        found.update(x for x in EXPLICIT.findall(line))
    _anchor_cache[path] = found
    return found


def md_files(project, paths=None):
    roots = [os.path.join(project, p) for p in paths] if paths else [project]
    out = []
    for root in roots:
        if os.path.isfile(root):
            out.append(root)
            continue
        for dirpath, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
            out.extend(os.path.join(dirpath, n) for n in sorted(names) if n.lower().endswith((".md", ".mdx")))
    return out


def check_file(project, path):
    root = os.path.abspath(project)
    rel = os.path.relpath(path, project).replace(os.sep, "/")
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = strip_code(fh.read().splitlines())
    problems = []
    for i, line in enumerate(lines, 1):
        targets = INLINE.findall(line) + HTML.findall(line)
        m = REFDEF.match(line)
        if m:
            targets.append(m.group(1))
        for target in targets:
            p = _problem(root, path, target)
            if p:
                problems.append({"file": rel, "line": i, "target": target, "problem": p})
    return problems


def _problem(root, src, target):
    if EXTERNAL.match(target):
        return None
    base, _, frag = target.partition("#")
    base = unquote(base.split("?", 1)[0])
    if not base:
        dest = src
    else:
        dest = os.path.normpath(os.path.join(root, base.lstrip("/")) if base.startswith("/") else
                                os.path.join(os.path.dirname(src), base))
        if os.path.commonpath([os.path.abspath(dest), root]) != root:
            return "aponta para fora do repositorio (no GitHub o link quebra)"
        if not os.path.exists(dest):
            return "arquivo ou pasta inexistente"
    if frag and os.path.isfile(dest) and dest.lower().endswith((".md", ".mdx")):
        frag = unquote(frag)
        if re.fullmatch(r"L\d+(?:-L\d+)?", frag):
            return None
        if frag not in anchors(dest) and frag.lower() not in anchors(dest):
            return "ancora #%s nao existe em %s" % (frag, os.path.relpath(dest, root).replace(os.sep, "/"))
    return None


def run(project, paths=None):
    files = md_files(project, paths)
    problems = []
    for f in files:
        problems += check_file(project, f)
    return {"files": len(files), "problems": problems, "ok": not problems}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    rep = run(os.path.abspath(a.project), a.paths or None)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        for p in rep["problems"]:
            print("%s:%d  %s  -> %s" % (p["file"], p["line"], p["target"], p["problem"]))
        print("%d arquivo(s), %d link(s) quebrado(s)" % (rep["files"], len(rep["problems"])))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
