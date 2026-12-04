#!/usr/bin/env python3
"""AISEF ui_reference (R-03, 0.20): captura uma referencia visual (URL ou print colado) com hash, para a entrevista
visual, a prancha e o esboco. E o caminho sem custo e sem MCP; o Playwright MCP serve para explorar, isto e a prova.

    python -I ui_reference.py add --project . --task T-012 --url https://exemplo.test --why "ritmo da lista" --allow-remote
    python -I ui_reference.py add --project . --project-level --image print.png --name painel-x --why "densidade"
    python -I ui_reference.py list --project . [--task T-012]

Grava em .aisef/reports/ui/<T>/reference/ (fatia) ou .aisef/design/references/ (projeto) as capturas em 375, 768 e
1440 px e um manifest.json com url, motivo, data e hash. URL remota so com --allow-remote: abrir o site e decisao do
usuario e os termos do site valem. Sem cliques nem digitacao: so carrega e captura. A referencia serve para
estrutura, ritmo e proporcao; nunca copie logo, marca, texto ou imagem dela.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ui_probe_io import sha256  # noqa: E402

WIDTHS = (375, 768, 1440)
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def ref_dir(project, task=None):
    root = os.path.join(os.path.abspath(project), ".aisef")
    return os.path.join(root, "reports", "ui", task, "reference") if task else os.path.join(root, "design", "references")


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "ref"


def load(project, task=None):
    p = os.path.join(ref_dir(project, task), "manifest.json")
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"references": []}


def _save(project, task, man):
    d = ref_dir(project, task)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(man, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def capture_url(url, out, name, widths=WIDTHS, chrome=None):
    """Capturas de pagina inteira de `url` em cada largura (reusa o Probe da sonda, sem passadas de teste)."""
    import cdp_client as cdp
    from ui_probe import Probe
    shots = []
    with cdp.Browser(chrome) as b:
        page = b.page()
        pr = Probe(page, out)
        # site de referencia costuma animar a entrada do conteudo: sem isso a captura sai vazia ou borrada (achado na R-02)
        for w in widths:
            pr.viewport(w)
            pr.load({"name": name, "url": url})
            settle(page)
            shots.append(dict(pr.shot("%s-w%d" % (name, w)), width=w))
    return shots


SETTLE_JS = """(async () => { const WAIT_MS = %d;
  const H = () => document.documentElement.scrollHeight, step = Math.max(300, innerHeight * 0.8);
  for (let y = 0; y < Math.min(H(), 8000); y += step) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); }
  scrollTo(0, 0); await new Promise(r => setTimeout(r, WAIT_MS));
  for (const a of document.getAnimations()) { try { const t = a.effect && a.effect.getComputedTiming(); if (t && isFinite(t.endTime)) a.finish(); } catch (e) {} }
  await new Promise(r => setTimeout(r, 300));
  return true;
})()"""


def settle(page, wait_ms=3500):
    """Rola a pagina inteira (dispara o que anima ao entrar na tela), espera e termina as animacoes finitas."""
    try:
        page.js(SETTLE_JS % wait_ms)
    except Exception:   # pagina que bloqueia a avaliacao: segue com a captura como esta
        pass


def add(project, why, task=None, url=None, image=None, name=None, allow_remote=False, widths=WIDTHS, chrome=None):
    if not (url or image) or (url and image):
        raise SystemExit("diga --url ou --image (um dos dois)")
    if not (why or "").strip():
        raise SystemExit("diga --why: o que esta referencia tem que a tela deve ter (estrutura, ritmo, densidade...)")
    out = ref_dir(project, task)
    man = load(project, task)
    name = _slug(name or url or os.path.splitext(os.path.basename(image))[0])
    if any(r["name"] == name for r in man["references"]):
        raise SystemExit("ja existe a referencia %r: use outro --name" % name)
    if url:
        from ui_probe import is_local
        if not is_local(url) and not allow_remote:
            raise SystemExit("endereco nao local: %s. Capturar site de terceiros e decisao do usuario (--allow-remote) e os "
                             "termos do site valem; prefira o print que ele colar (--image)" % url)
        try:
            shots = capture_url(url, out, name, widths, chrome)
        except Exception as exc:   # site lento ou que derruba o navegador: nada de captura orfa sem manifesto
            for w in widths:
                p = os.path.join(out, "shots", "%s-w%d.png" % (name, w))
                if os.path.exists(p):
                    os.remove(p)
            raise SystemExit("nao consegui capturar %s (%s: %s): nada foi gravado; tente de novo ou use o print (--image)"
                             % (url, type(exc).__name__, exc))
    else:
        if not image.lower().endswith(IMAGE_EXT) or not os.path.isfile(image):
            raise SystemExit("imagem nao encontrada ou formato nao aceito (%s): %s" % ("/".join(IMAGE_EXT), image))
        os.makedirs(os.path.join(out, "shots"), exist_ok=True)
        rel = "shots/%s%s" % (name, os.path.splitext(image)[1].lower())
        shutil.copyfile(image, os.path.join(out, rel))
        shots = [{"path": rel, "sha256": sha256(os.path.join(out, rel)), "width": None}]
    ref = {"name": name, "url": url, "image": os.path.basename(image) if image else None, "why": why.strip(),
           "added_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "shots": shots}
    man["references"].append(ref)
    _save(project, task, man)
    return ref


def verify(project, task=None):
    """Problemas (vazia = referencias intactas): captura sumida ou alterada depois de registrada."""
    base, out = ref_dir(project, task), []
    for r in load(project, task)["references"]:
        for s in r["shots"]:
            p = os.path.join(base, s["path"])
            if not os.path.isfile(p):
                out.append("%s: %s sumiu" % (r["name"], s["path"]))
            elif sha256(p) != s["sha256"]:
                out.append("%s: %s alterada depois de registrada" % (r["name"], s["path"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["add", "list", "verify"])
    ap.add_argument("--project", default=".")
    ap.add_argument("--task")
    ap.add_argument("--project-level", action="store_true", help="referencia do projeto inteiro (.aisef/design/references)")
    ap.add_argument("--url")
    ap.add_argument("--image")
    ap.add_argument("--name")
    ap.add_argument("--why", default="")
    ap.add_argument("--allow-remote", action="store_true")
    a = ap.parse_args(argv)
    if a.command != "list" and not (a.task or a.project_level):
        ap.error("diga --task <T> ou --project-level")
    task = None if a.project_level else a.task
    if a.command == "add":
        r = add(a.project, a.why, task, a.url, a.image, a.name, a.allow_remote)
        print("referencia %s: %d captura(s) em %s" % (r["name"], len(r["shots"]), ref_dir(a.project, task)))
    elif a.command == "list":
        for r in load(a.project, task)["references"]:
            print("%-24s %s  (%s)" % (r["name"], r["url"] or r["image"], r["why"]))
    else:
        probs = verify(a.project, task)
        print("referencias intactas" if not probs else "\n".join(probs))
        return 1 if probs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
