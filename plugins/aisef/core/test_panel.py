#!/usr/bin/env python3
"""Testes do painel: schema de dados, construtor, integridade, saneamento e renderizacao real em Chrome headless.

Uso: python3 -I test_panel.py <diretorio-de-trabalho-temporario>
"""
import copy
import html as html_mod
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import userlibs  # noqa: E402,F401
import jsonschema  # noqa: E402

import build_panel  # noqa: E402
import make_demo_project  # noqa: E402

work = sys.argv[1]
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)

schema = json.load(open(os.path.join(HERE, "panel-data.schema.v0.1.json"), encoding="utf-8"))
jsonschema.Draft202012Validator.check_schema(schema)
validator = jsonschema.Draft202012Validator(schema)
print("panel-data schema: valido (Draft 2020-12)")

results = []


def check(label, cond):
    results.append(bool(cond))
    print(("OK   " if cond else "FALHA"), label)


def fresh(name):
    dest = os.path.join(work, name)
    make_demo_project.make(os.path.join(dest, "project"))
    return dest


def run_build(dest):
    return build_panel.build(os.path.join(dest, "project"), os.path.join(dest, "panel"), HERE)


def edit_json(path, fn):
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    fn(d)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)


# ------------------------------------------------------------------ projeto integro
print("--- projeto integro")
base = fresh("base")
b = run_build(base)
errs = list(validator.iter_errors(b))
check("dados do painel validam no schema", not errs)
if errs:
    print("     ", errs[0].message[:200])
check("integridade ok, assinaturas e head verificados",
      b["manifest"]["integrity"]["status"] == "ok" and b["manifest"]["integrity"]["signatures_verified"] and b["manifest"]["integrity"]["head_verified"])
check("manifesto marca a visao como derivada, sem segredos nem raciocinio",
      b["manifest"]["derived"] is True and b["manifest"]["contains_secrets"] is False and b["manifest"]["contains_model_reasoning"] is False)
check("1 feature, 3 tarefas, 2 agentes", (len(b["features"]), len(b["tasks"]), len(b["agents"])) == (1, 3, 2))
f = b["features"][0]
check("progresso da feature: 1 de 3 tarefas concluidas (33%)", (f["tasks_completed"], f["tasks_total"], f["progress_pct"]) == (1, 3, 33))
check("RTM: REQ-001 coberto, REQ-002 em andamento, REQ-003 nao iniciado",
      [r["status"] for r in b["rtm"]] == ["covered", "in_progress", "not_started"])
check("requisitos cobertos na feature = 1", f["requirements_covered"] == 1)
t = {x["task_id"]: x for x in b["tasks"]}
check("T-003 aguarda T-002 (dependencia nao concluida)", t["T-003"]["blocked_by"] == ["T-002"] and t["T-001"]["blocked_by"] == [])
check("1 aprovacao pendente, com T-003 bloqueada e trabalho independente continuando",
      len(b["approvals"]["pending"]) == 1 and b["approvals"]["pending"][0]["blocked_task_ids"] == ["T-003"]
      and b["approvals"]["pending"][0]["independent_work_continues"] is True)
d0 = b["decisions"][0]
check("decisao arquitetural: escolhida OPT-A, 1 alternativa descartada, seguiu a recomendacao",
      d0["selected_option"]["option_id"] == "OPT-A" and [o["option_id"] for o in d0["discarded_alternatives"]] == ["OPT-B"] and d0["followed_recommendation"] is True)
check("riscos ordenados do mais grave: high, medium, medium", [r["severity"] for r in b["risks"]] == ["high", "medium", "medium"])
check("agente backend com T-002 em andamento", next(a for a in b["agents"] if a["agent_id"] == "backend-1")["tasks_in_progress"] == ["T-002"])
check("linha do tempo: do mais recente ao mais antigo, 11 eventos",
      len(b["timeline"]) == 11 and b["timeline"][0]["sequence"] == 10 and b["timeline"][-1]["sequence"] == 0)
check("execucao T-001: 6 testes passaram, 1 criterio atendido",
      b["executions"][0]["tests"]["passed"] == 6 and b["executions"][0]["criteria"]["met"] == 1)
eng = b["engineering"]
check("engenharia: 1 blueprint (BP-001) com 2 componentes, 2 endpoints, 1 entidade e 1 ameaca",
      len(eng) == 1 and eng[0]["blueprint_id"] == "BP-001" and len(eng[0]["components"]) == 2
      and len(eng[0]["endpoints"]) == 2 and len(eng[0]["entities"]) == 1 and len(eng[0]["threats"]) == 1)
check("engenharia: ER em Mermaid marca PK, dado pessoal e segredo, sem nenhum valor de dado",
      eng[0]["graphs"]["er"].startswith("erDiagram") and "uuid id PK" in eng[0]["graphs"]["er"]
      and '"segredo"' in eng[0]["graphs"]["er"] and '"pii"' in eng[0]["graphs"]["er"])
g = b["graphs"]["dependencies"]
check("grafo: 3 nos, 2 arestas (T-001 -> T-002 -> T-003), nenhum ausente",
      len(g["nodes"]) == 3 and [(e["from"], e["to"]) for e in g["edges"]] == [("T-001", "T-002"), ("T-002", "T-003")] and g["missing_nodes"] == [])
check("Mermaid comeca com 'flowchart TD' e tem a aresta n_T_001 --> n_T_002",
      g["mermaid"].startswith("flowchart TD") and "n_T_001 --> n_T_002" in g["mermaid"])
gw = g["waves"]
check("ondas: nenhuma executavel (T-002 em andamento), T-003 sem onda aguardando T-002, T-001 satisfeita",
      gw["error"] is None and gw["waves"] == [] and gw["satisfied"] == ["T-001"]
      and [(x["task"], x["wave"]) for x in gw["deferred"]] == [("T-003", None)])
for name in ("manifest", "overview", "features", "tasks", "rtm", "approvals", "decisions", "agents", "risks", "timeline", "graphs", "executions", "source_errors"):
    if not os.path.exists(os.path.join(base, "panel", "data", name + ".json")):
        check("arquivo por area gerado: " + name, False)
        break
else:
    check("um arquivo JSON por area gerado, alem do pacote e do data.js",
          os.path.exists(os.path.join(base, "panel", "panel-data.json")) and os.path.exists(os.path.join(base, "panel", "data.js")))
dj = open(os.path.join(base, "panel", "data.js"), encoding="utf-8").read()
check("data.js nao contem '<' cru (seguro para inclusao em pagina)", "<" not in dj and dj.startswith("window.AISEF_DATA = "))
check("chave privada nao esta no projeto (so a publica)", not any("PRIVATE" in open(os.path.join(dp, fn), "rb").read().decode("latin1")
      for dp, _, fns in os.walk(os.path.join(base, "project")) for fn in fns))

# 0.16: estado efetivo da feature, trabalho por papel, detalhe do gateway, decididas completas
check("feature com fatias abertas: estado efetivo em execucao, sem aceite", f["effective_status"] == "in_execution" and f["accepted_at"] is None, )
check("aprovacoes decididas: lista completa alem das 10 recentes",
      [a["request_id"] for a in b["approvals"]["decided"]][:len(b["approvals"]["recent"])] == [a["request_id"] for a in b["approvals"]["recent"]])
W = build_panel.agent_work([
    {"report_id": "RPT-T-1-1", "task_id": "T-1", "agent": {"agent_id": "implementer", "role": "implementer"}},
    {"report_id": "RPT-T-1-2", "task_id": "T-1", "agent": {"agent_id": "implementer", "role": "implementer"}},
    {"report_id": "RPT-T-1-REV-code-reviewer", "task_id": "T-1", "agent": {"agent_id": "code-reviewer", "role": "code-reviewer"}, "review": {}},
    {"report_id": "RPT-T-2-REV-code-reviewer", "task_id": "T-2", "agent": {"agent_id": "code-reviewer", "role": "code-reviewer"}},
    {"report_id": "RPT-T-1-VAL", "task_id": "T-1", "agent": {"agent_id": "validator", "role": "validator"}, "review": {}}])
check("trabalho por papel real: executor conta fatias executadas, revisor revisoes, validador validacoes (fatias distintas)",
      W == {"implementer": {"executed": 1, "reviews": 0, "validations": 0}, "code-reviewer": {"executed": 0, "reviews": 2, "validations": 0},
            "validator": {"executed": 0, "reviews": 0, "validations": 1}}, )
check("agentes do painel trazem o trabalho por papel", all(set(a["work"]) == {"executed", "reviews", "validations"} for a in b["agents"]))
check("execucoes marcam o papel do relatorio", all(e["kind"] in ("execution", "review", "validation") for e in b["executions"]))
dt = build_panel.timeline_detail({"event_type": "tool_used", "data": {"gateway": "deny", "reason": "sem permissao", "target": "cat   .env"}})
check("linha do tempo: negacao do gateway traz motivo e comando resumidos", dt == "sem permissao — cat .env"
      and build_panel.timeline_detail({"event_type": "task_completed", "data": {}}) is None)

mutated = copy.deepcopy(b); mutated["manifest"]["derived"] = False
check("schema rejeita manifesto que nao e derivado", bool(list(validator.iter_errors(mutated))))
mutated = copy.deepcopy(b); mutated["manifest"]["contains_model_reasoning"] = True
check("schema rejeita raciocinio de modelo nos dados", bool(list(validator.iter_errors(mutated))))
mutated = copy.deepcopy(b); mutated["tasks"][0]["status_extra"] = "x"
check("schema rejeita campo desconhecido em tarefa", bool(list(validator.iter_errors(mutated))))

# ------------------------------------------------------------------ integridade
print("--- integridade do historico")
d = fresh("tamper")
lp = os.path.join(d, "project", "audit", "log.jsonl")
lines = open(lp, encoding="utf-8").read().splitlines()
ev = json.loads(lines[4]); ev["summary"] = "T-001 iniciada (alterada por fora)"
lines[4] = json.dumps(ev, ensure_ascii=False)
open(lp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
bb = run_build(d)
check("evento adulterado: integridade 'broken' com erro de hash", bb["manifest"]["integrity"]["status"] == "broken" and any("hash" in e for e in bb["manifest"]["integrity"]["errors"]))
check("painel adulterado continua valido no schema (o aviso vem no manifesto)", not list(validator.iter_errors(bb)))
det = bb["manifest"]["integrity"].get("details") or []
alt = [x for x in det if x["level"] == "error" and x.get("event") and x["event"]["seq"] == 4]
check("U-02: o evento alterado vira um achado so, com o que, como e quando", len(alt) == 1 and alt[0]["kind"] == "altered"
      and alt[0]["event"]["at"] and alt[0]["before"]["seq"] == 3 and alt[0]["how"] and alt[0]["action"])
check("U-02: o resumo do evento afetado vai para o achado", alt and "alterada por fora" in (alt[0]["event"]["summary"] or ""))

d = fresh("truncate")
lp = os.path.join(d, "project", "audit", "log.jsonl")
lines = open(lp, encoding="utf-8").read().splitlines()
open(lp, "w", encoding="utf-8").write("\n".join(lines[:-2]) + "\n")
bb = run_build(d)
check("log truncado: detectado pelo head assinado", bb["manifest"]["integrity"]["status"] == "broken" and any("truncado" in e for e in bb["manifest"]["integrity"]["errors"]))
tr = [x for x in bb["manifest"]["integrity"].get("details") or [] if x["kind"] == "truncated"]
check("U-02: log cortado diz quantos eventos sumiram e qual e o ultimo que restou", tr and tr[0].get("missing") == 2 and tr[0]["event"]["seq"] == len(lines) - 3)

d = fresh("delete")
lp = os.path.join(d, "project", "audit", "log.jsonl")
lines = open(lp, encoding="utf-8").read().splitlines()
del lines[3]
open(lp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
bb = run_build(d)
det = [x for x in bb["manifest"]["integrity"].get("details") or [] if x["level"] == "error"]
check("U-02: um evento apagado no meio vira um achado so (nao um por evento deslocado)",
      len(det) == 1 and det[0]["kind"] == "removed" and det[0]["before"]["seq"] == 2 and det[0]["event"]["seq"] == 4)

d = fresh("nohead")
os.remove(os.path.join(d, "project", "audit", "head.json"))
bb = run_build(d)
check("sem head: 'warning' (truncamento nao detectavel), nao 'ok'", bb["manifest"]["integrity"]["status"] == "warning" and not bb["manifest"]["integrity"]["head_verified"])

d = fresh("nokeys")
shutil.rmtree(os.path.join(d, "project", "keys"))
bb = run_build(d)
check("sem chave publica: 'warning', assinaturas nao verificadas", bb["manifest"]["integrity"]["status"] == "warning" and not bb["manifest"]["integrity"]["signatures_verified"])

d = fresh("nolog")
shutil.rmtree(os.path.join(d, "project", "audit"))
bb = run_build(d)
check("sem log: 'warning' e painel vazio de eventos", bb["manifest"]["integrity"]["status"] == "warning" and bb["timeline"] == [])

# ------------------------------------------------------------------ fontes invalidas
print("--- contratos invalidos")
d = fresh("badcontract")
edit_json(os.path.join(d, "project", "contracts", "tasks", "T-002.json"), lambda x: x.__setitem__("acceptance_criteria", []))
bb = run_build(d)
check("contrato sem criterios de aceite fica fora das visoes e vai para source_errors",
      [e["file"] for e in bb["source_errors"]] == [os.path.join("contracts", "tasks", "T-002.json")] and len(bb["tasks"]) == 2)
check("RTM acusa vinculo quebrado para a tarefa excluida",
      next(r for r in bb["rtm"] if r["requirement_id"] == "REQ-002")["status"] == "broken_link"
      and next(r for r in bb["rtm"] if r["requirement_id"] == "REQ-002")["missing_task_ids"] == ["T-002"])
check("grafo registra a dependencia inexistente (T-002) como no ausente", bb["graphs"]["dependencies"]["missing_nodes"] == ["T-002"])
check("ondas: dependencia inexistente vira erro no painel (sem ondas) e nao derruba o construtor",
      "T-002" in (bb["graphs"]["dependencies"]["waves"]["error"] or "") and bb["graphs"]["dependencies"]["waves"]["waves"] == [])
check("dados continuam validos no schema", not list(validator.iter_errors(bb)))

d = fresh("badjson")
open(os.path.join(d, "project", "contracts", "tasks", "T-003.json"), "w").write("{ isto nao e json")
bb = run_build(d)
check("JSON ilegivel vai para source_errors sem derrubar o construtor", any("ilegivel" in " ".join(e["errors"]) for e in bb["source_errors"]))

# ------------------------------------------------------------------ saneamento
print("--- saneamento (Mermaid, segredos)")
EVIL = 'x"]; click n_T_001 call alert(1) <img src=x onerror=alert(2)> %%{init} `'
d = fresh("evil")
edit_json(os.path.join(d, "project", "contracts", "tasks", "T-002.json"), lambda x: x.__setitem__("title", EVIL))
bb = run_build(d)
mm = bb["graphs"]["dependencies"]["mermaid"]
labels = re.findall(r'\["([^"]*)"\]', mm)
check("rotulos do Mermaid so com caracteres seguros",
      labels and all(re.fullmatch(r"[A-Za-z0-9 _.,:+/\-À-ſ]*", l) for l in labels))
non_edge = [l for l in mm.splitlines() if "-->" not in l and "classDef" not in l]
check("nenhuma linha do Mermaid virou diretiva 'click' e nenhum caractere de controle sobrou nos rotulos",
      not any(l.strip().startswith("click") for l in mm.splitlines()) and not any(re.search(r"[()<>;`{}]", l) for l in non_edge)
      and all(re.fullmatch(r"\s*[A-Za-z0-9_]+ --> [A-Za-z0-9_]+", l) for l in mm.splitlines() if "-->" in l))

d = fresh("secret")
edit_json(os.path.join(d, "project", "approvals", "APR-001.json"),
          lambda x: x.__setitem__("summary", "Usar password=hunter2hunter2 e token ghp_" + "a" * 36 + " no deploy de teste."))
bb = run_build(d)
blob = json.dumps(bb)
check("segredos nas fontes foram mascarados no painel", "hunter2" not in blob and "ghp_" not in blob and "[REDACTED]" in blob)
check("manifesto contabiliza as redacoes e sobe o aviso", bb["manifest"]["redactions"] >= 2 and bb["manifest"]["integrity"]["status"] == "warning")
check("data.js tambem nao contem o segredo", "hunter2" not in open(os.path.join(d, "panel", "data.js"), encoding="utf-8").read())

# ------------------------------------------------------------------ pagina
print("--- Mermaid local (cache verificado por hash)")
import io  # noqa: E402
import urllib.request  # noqa: E402
saved_home, saved_open = os.environ.get("AISEF_HOME"), urllib.request.urlopen
os.environ["AISEF_HOME"] = os.path.join(work, "mmd-home")
urllib.request.urlopen = lambda *a, **k: io.BytesIO(b"window.mermaid = {render: evil};")
check("download adulterado do Mermaid e recusado e nada vai para o cache",
      build_panel.ensure_mermaid() is None and not os.path.exists(build_panel.mermaid_cache_path()))
urllib.request.urlopen = saved_open
if saved_home is None:
    os.environ.pop("AISEF_HOME")
else:
    os.environ["AISEF_HOME"] = saved_home

print("--- pagina HTML")
html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
check("uma unica atribuicao a .innerHTML na pagina (saida do Mermaid em modo strict)", len(re.findall(r"\.innerHTML\s*=", html)) == 1 and 'securityLevel: "strict"' in html)
check("favicon embutido (sem 404 de /favicon.ico)", '<link rel="icon" href="data:image/svg+xml' in html)
check("sem eval, document.write nem outerHTML", not re.search(r"\beval\s*\(|document\.write|outerHTML|insertAdjacentHTML", html))
script = re.findall(r"<script>(.*?)</script>", html, re.S)[0]
js_path = os.path.join(work, "panel_script.js")
open(js_path, "w", encoding="utf-8").write(script)
node = shutil.which("node")
if node:
    r = subprocess.run([node, "--check", js_path], capture_output=True, text=True)
    check("sintaxe do JavaScript do painel valida (node --check)", r.returncode == 0)
else:
    print("(node ausente: checagem de sintaxe pulada)")

chrome = (shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
          or shutil.which("chrome") or next((p for p in (
              os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
              os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
              os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe")) if os.path.exists(p)), None))


def dump(dest, tab, offline=False):
    build_panel.install_page(os.path.join(dest, "panel"))
    url = pathlib.Path(dest, "panel", "index.html").resolve().as_uri() + "#" + tab
    net = ["--host-resolver-rules=MAP * ~NOTFOUND"] if offline else []
    r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"] + net + [
                        "--virtual-time-budget=4000", "--enable-logging=stderr", "--v=0", "--dump-dom", url],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    # O dump inclui o codigo-fonte dos <script>. Sem remove-lo, textos que existem so no codigo
    # (rotulos da interface) passariam como se tivessem sido renderizados.
    return re.sub(r"<script\b.*?</script>", "", r.stdout, flags=re.S), r.stderr


if chrome:
    expected = {
        "overview": ["Integridade do histórico verificada", "Saúde do processo", "Fatias"],
        "features": ["FEAT-001", "Autenticacao JWT", "Entregas no tempo"],
        "tasks": ["T-001", "Gerar access token", "Entregas no tempo", "RPT-001"],
        "rtm": ["REQ-001", "Coberto", "Não iniciado", "FEAT-001"],
        "approvals": ["Escopo de trabalho em dev para a T-003", "o trabalho independente continua", "APR-000", "Decida no chat", "aisef_project.py decide --project . --request APR-001 --choice approve"],
        "decisions": ["Algoritmo de assinatura do JWT", "seguiu a recomendação", "HS256"],
        "agents": ["Agente Backend", "Agente Validador"],
        "risks": ["Algoritmo de assinatura mal escolhido", "Regressao nas rotas protegidas"],
        "timeline": ["concluida", "Escopo para T-003 aguardando aprovacao"],
        "engineering": ["Comparativo de blueprints", "BP-001", "Clique numa linha do comparativo"],
        # Engenharia abre sem blueprint escolhido; o link direto abre o desenho
        "engineering/BP-001": ["Comparativo de blueprints", "Desenho tecnico da autenticacao JWT", "POST /auth/token", "Token forjado", "dado pessoal", "MIG-1"],
        # telas novas (hash canonico), com os mesmos conteudos
        # Agora: o que roda, o que depende de voce e a saude do processo; mapa e raias ficam no Mapa dos agentes
        "agora": ["Integridade do histórico verificada", "1 decisão sua", "Esperando você", "esperando outra fatia", "Saúde do processo",
                  "interrupções por fatia concluída", "fatias concluídas com validação independente", "aprovadas na 1ª validação", "Rastreabilidade"],
        "trabalho": ["FEAT-001", "Gerar access token", "Entregas no tempo"],
        "mapa": ["Mapa dos agentes", "Quem disparou quem", "No tempo", "Mapa de execução", "Em paralelo"],
        "mapa/arvore": ["Quem disparou quem", "Orquestrador", "Mapa de execução"],
        "agora/atalhos": ["Lacunas de prova", 'href="#rastro"', 'href="#hist"'],
        "rastreabilidade": ["REQ-001", "Coberto", "Cobertura", "cobertos", "Matriz de prova", "Cadeia de prova"],
        "governanca": ["Escopo de trabalho em dev para a T-003", "HS256", "Regressao nas rotas protegidas", "Linha das decisões", "Riscos abertos", "Pedidos decididos"],
        "governanca/decisoes": ["seguiu a recomendação"],
        "historico": ["concluida", "Origem dos dados", "hash ", 'class="day"', "eventos", "Quando o trabalho acontece", "Assinaturas Ed25519", "Âncora externa"],
        "agentes": ["Agente Backend", "Agente Validador", "A equipe lado a lado", "agentes trabalharam", "De primeira"],
        "dependencias": [],
        "deps": [],  # tratado a parte: SVG do Mermaid (com internet) ou codigo de fallback (sem internet)
    }
    js_errors = []
    for tab, needles in expected.items():
        out, err = dump(base, tab)
        body = out[out.find("<body"):] if "<body" in out else out
        missing = [n for n in needles if n not in body]
        if tab in ("deps", "dependencias"):
            drawn = "<svg" in body
            fallback = "flowchart TD" in body and "n_T_001 --&gt; n_T_002" in body
            print("      (deps: %s)" % ("diagrama SVG desenhado pelo Mermaid" if drawn else "fallback com o codigo Mermaid" if fallback else "NADA"))
            missing = [] if (drawn or fallback) else ["svg ou fallback"]
        check("Chrome renderiza a aba '%s' com o conteudo esperado" % tab, not missing)
        if missing:
            print("      faltando:", missing)
        js_errors += [l for l in err.splitlines() if "Uncaught" in l or "SyntaxError" in l or "TypeError" in l]
    check("nenhum erro de JavaScript no console durante todas as telas e aliases", not js_errors)
    if js_errors:
        print("     ", js_errors[:3])

    out, _ = dump(base, "agora")
    check("Chrome: pagina estatica (file://) mostra o indicador 'estatico' no cabecalho", "estático · gerado" in out)
    body = out[out.find("<body"):]
    # autoteste da propria pagina em 375 px: nenhuma tela rola na horizontal; filtros, gaveta e rolagem sobrevivem a atualizacao ao vivo
    build_panel.install_page(os.path.join(base, "panel"))
    url = pathlib.Path(base, "panel", "index.html").resolve().as_uri() + "?selftest=1#agora"
    r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--window-size=375,800",
                        "--virtual-time-budget=6000", "--dump-dom", url], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    m = re.search(r'<pre id="selftest"[^>]*>(.*?)</pre>', r.stdout, re.S)
    st = json.loads(html_mod.unescape(m.group(1))) if m and m.group(1).strip() else {}
    over = {k: v for k, v in (st.get("overflow") or {}).items() if v > 0}
    check("Chrome 375 px: nenhuma das 8 telas rola na horizontal", bool(st) and len(st.get("overflow") or {}) == 8 and not over)
    check("Chrome: filtro, feature, gaveta aberta e rolagem sobrevivem a atualizacao ao vivo", bool(st) and all((st.get("kept") or {}).values()))
    check("Chrome: arrastar com o mouse rola o mapa/raias; o clique do arrasto nao abre a gaveta e o clique simples abre",
          bool(st.get("pan")) and all(st["pan"].values()))
    if not (st.get("pan") and all(st["pan"].values())):
        print("      arrastar:", st.get("pan"))
    if over or not st or not all((st.get("kept") or {}).values()):
        print("      autoteste:", st)
    out, _ = dump(base, "fatias")
    check("Chrome: entregas no tempo tem uma linha por feature e as fatias abrem a gaveta",
          'class="dl-feat' in out and all('data-open="T-00%d"' % i in out for i in (1, 2, 3)))
    check("Chrome: a feature abre por um botao com aria-expanded e nenhum ponto clicavel fica dentro de <summary>",
          'class="dl-label"' in out and 'aria-expanded="true"' in out and 'summary class="dl-row"' not in out)
    out, _ = dump(base, "rastreabilidade")
    check("Chrome: matriz de prova marca a feature escolhida e a cadeia mostra so ela",
          out.count('class="pm-g on"') == 1 and 'aria-pressed="true"' in out and "Cadeia de prova" in out)
    out, _ = dump(base, "engineering", offline=True)
    body = out[out.find("<body"):]
    check("Chrome: Engenharia abre so com o comparativo, sem blueprint escolhido", "Comparativo de blueprints" in body
          and "POST /auth/token" not in body and 'aria-selected="true"' not in body)
    out, _ = dump(base, "engineering/BP-001", offline=True)
    body = out[out.find("<body"):]
    check("Chrome sem rede: link direto da Engenharia desenha arquitetura e ER (2 SVGs)", body.count("<svg") >= 2)
    out, _ = dump(base, "deps", offline=True)
    check("Chrome sem rede: Mermaid local desenha o diagrama (SVG)", "<svg" in out[out.find("<body"):])

    tamper = os.path.join(work, "tamper")
    out, _ = dump(tamper, "overview")
    check("Chrome: log adulterado mostra o aviso de integridade comprometida", "O histórico de auditoria foi adulterado" in out and 'class="ibox broken' in out and "Quando pode ter acontecido" in out)

    out, _ = dump(os.path.join(work, "evil"), "tasks")
    check("Chrome: HTML injetado num titulo e exibido como texto, nao interpretado",
          "&lt;img src=x onerror=alert(2)&gt;" in out and "<img src=x" not in out and "<img src=\"x\"" not in out)
    out, _ = dump(os.path.join(work, "secret"), "approvals")
    check("Chrome: segredo mascarado nao aparece na pagina", "hunter2" not in out and "REDACTED" in out)

    out, _ = dump(os.path.join(work, "nolog"), "overview")
    check("Chrome: sem log aparece o aviso (nao 'verificado')", 'class="ibox warning' in out and "verificada: cadeia" not in out)

    nodata = os.path.join(work, "nodata"); os.makedirs(os.path.join(nodata, "panel"))
    out, _ = dump(nodata, "overview")
    check("Chrome: sem data.js a pagina explica o que fazer", "data.js não encontrado" in out)
else:
    print("(Chrome ausente: renderizacao real pulada)")

n_fail = results.count(False)
print("\n%d verificacoes, %d falhas" % (len(results), n_fail))
sys.exit(0 if n_fail == 0 else 1)
