#!/usr/bin/env python3
"""Testes da N-02: atlas do projeto (build_atlas.py e a skill aisef-atlas). Cobre o projeto de exemplo gerando HTML com
todas as features, feature sem nota usando o objetivo do contrato, nota velha marcada para refazer (e a lista de notas),
arquivos tocados e mapa do codigo, Markdown com escape e tabela, mascara de segredo, nenhuma referencia de rede e o
modo atlas no prompt do doc-updater."""
import html.parser
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["AISEF_HOME"] = os.path.join(work, "home")
import aisef_new  # noqa: E402
import aisef_project as ap  # noqa: E402
import build_atlas as ba  # noqa: E402

fails = total = 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


class Tags(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.bad, self.ids = [], [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag not in ("meta", "link", "input", "br", "img", "hr"):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            self.bad.append((tag, self.stack[-1:], self.getpos()))
        else:
            self.stack.pop()


def write(rel, text):
    p = os.path.join(proj, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def build():
    r = ba.build(proj, out)
    with open(out, encoding="utf-8") as fh:
        return r, fh.read()


try:
    proj = os.path.join(work, "p")
    os.makedirs(proj)
    ap.init(proj, "PRJ-A", "atlas", "dev")
    ap.activate_agents(proj)
    aisef_new.cmd_feature(proj, json.loads(json.dumps(aisef_new.EXAMPLES["feature"])))
    adir = os.path.join(proj, ".aisef")
    feats = sorted(os.path.basename(p)[:-5] for p in os.listdir(os.path.join(adir, "contracts", "features")) for p in [p] if p.endswith(".json"))
    fid = feats[0]
    with open(os.path.join(adir, "contracts", "features", fid + ".json"), encoding="utf-8") as fh:
        feat = json.load(fh)
    write("src/auth/reset.py", "def reset():\n    return 1\n")
    write(".aisef/reports/RPT-900.json", json.dumps({"report_id": "RPT-900", "task_id": "T-010",
                                                       "files": {"created": [{"path": "src/auth/reset.py"}], "modified": ["migrations/001.sql"]}}))
    write(".aisef/discovery.md", "# Discovery\n\nProjeto de **teste** com <script>alert(1)</script>.\n\n| ID | Requisito |\n|---|---|\n"
          "| RF-01 | Redefinir senha |\n\nChave: api_key=sk-live-1234567890abcdefghijklmnop\n")
    write("docs/adr/0001-pilha.md", "# ADR 0001: pilha\n")
    write(".aisef/domain/glossario.md", "# Glossário\n\n- **Link**: token de uso único\n")
    out = os.path.join(proj, "docs", "atlas", "index.html")

    r, page = build()
    check("gera o HTML no padrao docs/atlas/index.html", os.path.isfile(out) and r["features"] == len(feats), r)
    p = Tags()
    p.feed(page)
    check("HTML bem formado (tags fecham na ordem)", not p.bad and not p.stack, (p.bad[:5], p.stack[:5]))
    check("toda feature tem secao e entrada no indice", all(("f-" + f) in p.ids and 'href="#f-%s"' % f in page for f in feats))
    check("feature sem nota usa o objetivo do contrato", re.sub(r"\s+", " ", feat["objective"])[:40] in page)
    check("requisitos e criterios entram", feat["requirements"][0]["id"] in page and feat["acceptance_criteria"][0]["id"] in page)
    check("fatias com estado", "T-010" in page and "T-011" in page and 'class="chip st-' in page)
    check("arquivos tocados vem dos relatorios", "src/auth/reset.py" in page and "migrations/001.sql" in page)
    check("mapa do codigo liga pasta a feature", 'id="codigo"' in page and "<code>src/auth</code>" in page)
    check("discovery com escape (nada de <script> vivo)", "<script>alert" not in page and "&lt;script&gt;" in page)
    check("tabela Markdown do discovery vira tabela", "<th>Requisito</th>" in page and "<td>RF-01</td>" in page)
    check("ADR listado", "ADR 0001: pilha" in page)
    check("dominio entra quando existe", 'id="dominio"' in page and "Glossário" in page)
    check("segredo mascarado", "sk-live-1234567890" not in page and "[REDACTED]" in page and r["redactions"] >= 1)
    ext = re.findall(r"""(?:src|href)\s*=\s*["'](?:https?:)?//""", page) + re.findall(r"@import|url\(\s*['\"]?https?:", page)
    check("nada de rede: sem script, folha ou fonte externa", not ext, ext[:3])
    check("busca e indice no proprio HTML", 'id="q"' in page and "nav class=\"toc\"" in page)
    check("impressao tratada", "@media print" in page)

    # ------------------------------------------------------------ notas
    todo = {n["feature_id"]: n for n in ba.notes_todo(proj)}
    check("feature sem nota aparece na lista (missing) com o cabecalho pronto", todo.get(fid, {}).get("reason") == "missing"
          and todo[fid]["header"].startswith("<!-- atlas-hash: "))
    write(".aisef/atlas/notes/%s.md" % fid, todo[fid]["header"] + "\n\nA pessoa pede um link e **troca a senha** por ele.\n")
    r, page = build()
    check("nota em dia substitui o objetivo e sai do pendente", "troca a senha" in page and fid not in {n["feature_id"] for n in ba.notes_todo(proj)})
    check("nota em dia nao tem aviso", 'data-note="ok"' in page and r["stale_notes"] == 0)
    write("src/auth/reset.py", "def reset():\n    return 2\n")
    r, page = build()
    check("codigo mudou depois da nota: marcada para refazer", r["stale_notes"] == 1 and "precisa ser refeita" in page)
    check("nota velha volta para a lista (stale)", {n["feature_id"]: n["reason"] for n in ba.notes_todo(proj)}.get(fid) == "stale")
    check("cabecalho da nota nao aparece no atlas", "atlas-hash" not in page)

    out2 = os.path.join(adir, "atlas", "index.html")
    ba.build(proj, out2)
    check("--out .aisef/atlas funciona (fora do Git)", os.path.isfile(out2))

    # ------------------------------------------------------------ skill e prompt
    with open(os.path.join(ROOT, "plugins", "aisef", "agents", "doc-updater.md"), encoding="utf-8") as fh:
        check("doc-updater tem o modo atlas", "## Modo atlas" in fh.read())
    with open(os.path.join(ROOT, "plugins", "aisef", "skills", "aisef-atlas", "SKILL.md"), encoding="utf-8") as fh:
        sk = fh.read()
    check("skill tem os dois passos (notas e build)", "build_atlas.py notes" in sk and "build_atlas.py build" in sk)
    with open(os.path.join(HERE, "build_atlas.py"), encoding="utf-8") as fh:
        check("build_atlas.py cabe em 500 linhas", sum(1 for _ in fh) <= 500)
finally:
    shutil.rmtree(work, ignore_errors=True)

print("\n%d/%d ok" % (total - fails, total))
sys.exit(1 if fails else 0)
