#!/usr/bin/env python3
"""Testes da P-04/P-05 (0.19): previa da fatia de UI, aprovacao so do usuario, invalidacao por mudanca e pedido de
mudanca como retrabalho. Sem navegador: as capturas da sonda e do antes sao arquivos de exemplo."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["AISEF_HOME"] = os.path.join(work, "home")
import aisef_project as ap  # noqa: E402
import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402
import ui_preview as up  # noqa: E402

fails = total = 0
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb" if isinstance(data, bytes) else "w", **({} if isinstance(data, bytes) else {"encoding": "utf-8"})) as fh:
        fh.write(data if isinstance(data, (bytes, str)) else json.dumps(data))


proj = os.path.join(work, "p")
os.makedirs(proj)
subprocess.run(["git", "init", "-q", proj], check=True)
subprocess.run(["git", "-C", proj, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "base"], check=True)
ap.init(proj, "PRJ-U", "preview", "dev")
root = ap.aisef_dir(proj)
TID = "T-020"
TASK = {"task_id": TID, "feature_id": "FEAT-1", "title": "Tela de fila", "touches": ["ui"], "state": {"status": "executed"},
        "ui_behavior": {"routes": [{"name": "fila", "path": "/fila"}], "widths": {}, "overflow": [], "interactions": [], "states": []}}
write(os.path.join(root, "contracts", "tasks", TID + ".json"), TASK)
ui = up.ui_dir(proj, TID)
for w in (375, 768, 1440):
    write(os.path.join(ui, "probe", "shots", "fila-w%d.png" % w), PNG + str(w).encode())
write(os.path.join(ui, "probe", "report.json"), {"routes": [{"name": "fila", "url": "x"}], "findings": [{"severity": "low", "rule": "UI-CLIPPED"}],
                                                 "shots": [{"route": "fila", "width": w, "path": "shots/fila-w%d.png" % w} for w in (375, 768, 1440)]})
write(os.path.join(ui, "before", "shots", "fila-w375.png"), PNG + b"antes")
write(os.path.join(ui, "before", "manifest.json"), {"task_id": TID, "routes": [{"name": "fila", "new": False,
                                                                                 "shots": [{"width": 375, "path": "shots/fila-w375.png"}]}]})
write(os.path.join(ui, "stress", "hash-longo.png"), PNG + b"pior")
write(os.path.join(ui, "proposals.json"), ["impeccable pediu raio 12px; tokens dizem 8px"])
write(os.path.join(proj, "src", "fila.css"), ".fila{display:grid}\n")
write(os.path.join(proj, "outro", "trabalho.py"), "x = 1\n")   # outra sessao, sem commit, fora do escopo (piloto P-07)
write(os.path.join(proj, "src", "fonte.woff2"), b"wOF2\x00\x01\x00\x00" + b"\x00" * 64)   # binario novo (piloto H-04)
import ui_reference  # noqa: E402
write(os.path.join(work, "cand.png"), PNG + b"c")
ui_reference.add(proj, "fila com estados", image=os.path.join(work, "cand.png"), name="candidata-plain")
TASK["scope"] = {"paths_allowed": ["src/**"]}
write(os.path.join(root, "contracts", "tasks", TID + ".json"), TASK)


def rules(status):
    t = json.load(open(os.path.join(root, "contracts", "tasks", TID + ".json"), encoding="utf-8"))
    t["state"]["status"] = status
    rep = cp.Report()
    r5._preview(rep, "tarefa " + TID, TID, status, root)
    return [f["rule"] for f in rep.findings]


import aisef_next  # noqa: E402
g = up.gate(proj, TASK)
check("R-10: sem parecer do design-critic, a acao e dispara-lo (automatico, nao decisao do usuario)",
      g and g["kind"] == "ui_critique" and not g["user_decision"] and "design-critic" in g["hint"])
check("R-10: next poe o critico como trabalho automatizavel, nunca validar antes",
      [a["kind"] for a in aisef_next.compute_next(proj)["actions"] if a.get("task_id") == TID] == ["ui_critique"])
write(os.path.join(ui, "critique.json"), {"verdict": "BLOCK", "scores": {"hierarchy": 2}, "fixes": ["titulo em 2xl"]})
check("R-10: critico deu BLOCK: volta ao executor antes de incomodar o usuario", "BLOCK" in up.gate(proj, TASK)["hint"])
write(os.path.join(ui, "critique.json"), {"verdict": "APPROVE", "scores": {"hierarchy": 4}, "fixes": [], "report_id": "R-C1"})
g = up.gate(proj, TASK)
check("modo continuo: sem previa, para com a acao de gerar (decisao do usuario, nunca validar)", g and g["kind"] == "ui_preview" and "build" in g["cmd"])
check("modo continuo: next nao manda validar a fatia sem previa aprovada",
      not [a for a in aisef_next.compute_next(proj)["actions"] if a.get("kind") == "validate" and a.get("task_id") == TID])
check("sem previa, fatia executada: UI-PREVIEW-MISSING", rules("executed") == ["UI-PREVIEW-MISSING"])
check("concluida de antes da 0.19 sem previa nenhuma: nao cobra", rules("completed") == [])
man = up.build(proj, TID)
html = open(os.path.join(ui, "preview", "index.html"), encoding="utf-8").read()
check("a previa tem todas as secoes", all(s in html for s in ("Antes e depois", "Pior caso", "O que mudou no código", "Como a sonda viu",
                                                               "Propostas fora dos tokens", "Sua decisão")))
check("antes x depois em 375, 768 e 1440; sem antes em 768 diz que nao foi capturado",
      [r["width"] for r in man["rows"]] == [375, 768, 1440] and man["rows"][0]["before"] and man["rows"][1]["before_note"] == "antes nao capturado")
check("o diff resumido traz os arquivos novos do escopo e deixa de fora outro trabalho sem commit",
      [f["path"] for f in man["changed"]] == ["src/fila.css", "src/fonte.woff2"] and man["changed"][0]["new"], man["changed"])
check("arquivo binario novo (fonte) entra como binario, sem contar linhas",
      man["changed"][1].get("binary") and man["changed"][1]["added"] == 0 and "binário" in html)
check("referencia so candidata nao aparece como escolhida pelo usuario",
      "Referências candidatas" in html and "você ainda não escolheu" in html and "O que você escolheu" not in html)
check("as imagens ficam dentro da previa (abre offline)", all(r["after"].startswith("img/") for r in man["rows"]) and set(man["files"]) >= {r["after"] for r in man["rows"]})
check("executada com previa: nada", rules("executed") == [])
check("validada sem aprovacao: UI-PREVIEW-UNAPPROVED", rules("validated") == ["UI-PREVIEW-UNAPPROVED"])

req = up.request(proj, TID)
check("pedido ui_preview pendente com o hash do manifesto", req["status"] == "pending" and req["ui_preview"]["manifest_sha256"] == up.manifest_sha(proj, TID))
try:
    ap.decide(proj, req["request_id"], "request_changes")
    msg = ""
except SystemExit as e:
    msg = str(e)
check("pedido pendente: o next espera, sem acao duplicada", up.gate(proj, TASK).get("pending_request") == req["request_id"])
check("pedir mudanca sem comentario e recusado (nada gravado)", "comentario" in msg)
ap.decide(proj, req["request_id"], "request_changes", note="o hash estoura no celular")
t = json.load(open(os.path.join(root, "contracts", "tasks", TID + ".json"), encoding="utf-8"))
check("pedido de mudanca: fatia volta a in_progress com tentativa 2", t["state"]["status"] == "in_progress" and t["state"]["attempt"] == 2)
check("o comentario fica para o proximo pacote", up.feedback(proj, TID)[-1]["note"] == "o hash estoura no celular")
import aisef_context  # noqa: E402
warns = []
pack_ui = aisef_context._ui_for(t, warns, proj)
check("pacote de contexto: receita, precedencia e o pedido do usuario", pack_ui["recipe"] and pack_ui["precedence"]
      and pack_ui["feedback"][-1]["note"].startswith("o hash") and any("pediu mudanca" in w for w in warns))

write(os.path.join(proj, "src", "fila.css"), ".fila{display:grid;overflow-wrap:anywhere}\n")
man2 = up.build(proj, TID)
check("nova previa: tentativa 2, compara com a anterior e mostra o pedido",
      man2["attempt"] == 2 and man2["previous"]["attempt"] == 1 and os.path.isfile(os.path.join(ui, "preview-history", "attempt-1", "index.html"))
      and "o hash estoura" in open(os.path.join(ui, "preview", "index.html"), encoding="utf-8").read())
stale = up.request(proj, TID)
req2 = up.request(proj, TID)   # previa refeita na mesma tentativa: pedido novo, o antigo fica superseded
old2 = json.load(open(os.path.join(root, "approvals", stale["request_id"] + ".json"), encoding="utf-8"))
check("pedido refeito na mesma tentativa: id novo e o antigo substituido", req2["request_id"] != stale["request_id"]
      and old2["status"] == "superseded" and old2["superseded_by"] == req2["request_id"])
check("R-11: proposta fora dos tokens deixa o risco do pedido em medium", req2["risk"]["level"] == "medium" and req2["risk"]["items"])
ap.decide(proj, req2["request_id"], "approve", rating=4, aspects=["titulo podia ser maior"])
taste = json.load(open(os.path.join(ui, "taste.json"), encoding="utf-8"))
check("R-11: nota e aspectos do usuario gravados ao aprovar", taste[-1]["rating"] == 4 and taste[-1]["aspects"] == ["titulo podia ser maior"]
      and taste[-1]["status"] == "approved")
html2 = open(os.path.join(ui, "preview", "index.html"), encoding="utf-8").read()
check("R-11: a previa traz as perguntas de gosto e o parecer do critico", "Está bonita?" in html2 and "Parecer do crítico de design" in html2)
check("aprovada pelo usuario: validada sem achado", rules("validated") == [])
check("modo continuo: aprovada e intacta, segue", up.gate(proj, TASK) is None)
write(os.path.join(proj, "src", "fila.css"), ".fila{display:block}\n")
check("codigo mudado depois da aprovacao: UI-PREVIEW-UNAPPROVED", rules("validated") == ["UI-PREVIEW-UNAPPROVED"])
write(os.path.join(proj, "src", "fila.css"), ".fila{display:grid;overflow-wrap:anywhere}\n")
check("de volta ao aprovado: limpo", rules("validated") == [])
with open(os.path.join(ui, "preview", man2["rows"][0]["after"]), "ab") as fh:
    fh.write(b"x")
check("captura alterada depois da aprovacao: acusada", rules("validated") == ["UI-PREVIEW-UNAPPROVED"] and up.verify(proj, TID))

os.remove(os.path.join(ui, "critique.json"))
check("R-10: validada sem o parecer do critico: UI-CRITIQUE-MISSING", "UI-CRITIQUE-MISSING" in rules("validated"))

shutil.rmtree(work, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
