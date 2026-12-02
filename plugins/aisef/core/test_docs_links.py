#!/usr/bin/env python3
"""Testes da N-01: modo github do doc-updater e a checagem de links do Markdown (md_links.py). Cobre link quebrado,
ancora inexistente (slug do GitHub, titulos repetidos, id explicito), link para fora do repositorio, link externo nao
seguido, codigo ignorado, raiz do repositorio com '/', o CLI e o bloco no prompt gerado."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import md_links  # noqa: E402

fails = total = 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))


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


try:
    proj = os.path.join(work, "repo")
    write("docs/guia.md", "# Guia de uso\n\n## Instalação rápida\n\n## Configuração (opcional)\n\n## Exemplo\n\n## Exemplo\n\n"
          "<a id=\"ancora-manual\"></a>\n\n## `config.json` e **flags**\n")
    write("docs/img/diagrama.png", "x")
    write("README.md", "\n".join([
        "# Projeto",                                                   # 1
        "Veja o [guia](docs/guia.md) e a [instalação](docs/guia.md#instalação-rápida).",       # 2
        "[Config](docs/guia.md#configuração-opcional) e [segundo exemplo](docs/guia.md#exemplo-1).",  # 3
        "[manual](docs/guia.md#ancora-manual) [flags](docs/guia.md#configjson-e-flags) ![d](docs/img/diagrama.png)",  # 4
        "[raiz](/docs/guia.md) [pasta](docs/) [aqui](#projeto) [site](https://exemplo.test/nao-existe)",  # 5
        "[quebrado](docs/nao-existe.md)",                              # 6
        "[ancora ruim](docs/guia.md#nao-tem)",                         # 7
        "[fora](../segredo.md)",                                       # 8
        "`[codigo](nao/conta.md)`",                                    # 9
        "```",                                                         # 10
        "[bloco](tambem/nao/conta.md)",                                # 11
        "```",                                                         # 12
        "[ref]: docs/sumiu.md",                                        # 13
        "<img src=\"docs/img/falta.png\">",                            # 14
        "[local ruim](#nao-existe-aqui) [linha](docs/guia.md#L10)",    # 15
        "[com espaço](docs/guia%20velho.md)",                          # 16
    ]) + "\n")
    rep = md_links.run(proj)
    got = {(p["line"], p["target"]) for p in rep["problems"]}
    msgs = {p["line"]: p["problem"] for p in rep["problems"]}
    check("arquivo inexistente acusado", (6, "docs/nao-existe.md") in got, sorted(got))
    check("ancora inexistente acusada", (7, "docs/guia.md#nao-tem") in got and "nao existe" in msgs[7])
    check("link para fora do repositorio acusado", (8, "../segredo.md") in got and "fora do repositorio" in msgs[8])
    check("definicao de referencia conferida", (13, "docs/sumiu.md") in got)
    check("<img src> em HTML conferido", (14, "docs/img/falta.png") in got)
    check("ancora local inexistente acusada", (15, "#nao-existe-aqui") in got)
    check("caminho com %20 decodificado e conferido", (16, "docs/guia%20velho.md") in got)
    good = [l for l, _ in got if l in (1, 2, 3, 4, 5)]
    check("links bons nao sao acusados (acento, parenteses, repetido -1, id explicito, codigo no titulo, /raiz, pasta)", not good,
          sorted(x for x in got if x[0] in (2, 3, 4, 5)))
    check("link externo nao e seguido (sem rede)", not any("exemplo.test" in t for _, t in got))
    check("codigo inline e bloco cercado ficam de fora", not any(l in (9, 11) for l, _ in got))
    check("ancora de linha (#L10) aceita", not any(t.endswith("#L10") for _, t in got))
    check("contagem exata de problemas", len(got) == 7, sorted(got))

    check("slug do GitHub: acento fica, pontuacao sai", md_links.slug("Instalação rápida!") == "instalação-rápida")
    check("slug do GitHub: codigo e negrito saem", md_links.slug("`config.json` e **flags**") == "configjson-e-flags")

    only = md_links.run(proj, ["docs"])
    check("--paths restringe aos arquivos pedidos", only["files"] == 1 and only["ok"])

    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "md_links.py"), "--project", proj, "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    check("CLI sai 1 com link quebrado e entrega JSON", r.returncode == 1 and len(json.loads(r.stdout)["problems"]) == 7, r.stderr[-300:])
    write("README.md", "# Projeto\n\n[guia](docs/guia.md)\n")
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "md_links.py"), "--project", proj],
                       capture_output=True, text=True, encoding="utf-8")
    check("CLI sai 0 sem problema", r.returncode == 0, r.stdout[-200:])

    # ------------------------------------------------------------ prompt e catalogo
    with open(os.path.join(ROOT, "plugins", "aisef", "agents", "doc-updater.md"), encoding="utf-8") as fh:
        txt = fh.read()
    check("prompt gerado do doc-updater tem o modo github", "## Modo github" in txt)
    check("modo github exige md_links e checagem de texto como prova", "md_links.py" in txt and "slop_report.py" in txt)
    check("modo github manda rodar os comandos antes de escrever", "Rode cada comando" in txt)
    with open(os.path.join(ROOT, "plugins", "aisef", "skills", "aisef", "SKILL.md"), encoding="utf-8") as fh:
        check("orquestrador sabe pedir 'documentar no GitHub'", "modo github" in fh.read())
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "md_links.py"), "--project", ROOT], capture_output=True, text=True, encoding="utf-8")
    check("os docs do proprio AISEF nao tem link quebrado", r.returncode == 0, r.stdout[-400:])
finally:
    shutil.rmtree(work, ignore_errors=True)

print("\n%d/%d ok" % (total - fails, total))
sys.exit(1 if fails else 0)
