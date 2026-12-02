#!/usr/bin/env python3
"""Testes da V-02: modos de design por fatia de UI (ui_design.modes) e o roteamento de skills. Cobre o catalogo, o
schema, o gerador, o pacote de contexto (so a skill do modo; sem modo, igual a antes), a deteccao de skill instalada
(projeto, usuario e cache de plugin), os avisos DESIGN-SKILL-ABSENT e DESIGN-MODE-REF-MISSING e os prompts gerados."""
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
HOME = os.path.join(work, "user")   # o ~ do teste: as skills "instaladas" ficam aqui
os.environ["HOME"] = os.environ["USERPROFILE"] = HOME
import aisef_context  # noqa: E402
import aisef_new  # noqa: E402
import aisef_project as ap  # noqa: E402
import aisef_ui  # noqa: E402
import check_project as cp  # noqa: E402
import check_rules_5 as r5  # noqa: E402

fails = total = 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def install(base, name):
    d = os.path.join(base, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as fh:
        fh.write("---\nname: %s\n---\n" % name)


def path(*p):
    return os.path.join(proj, ".aisef", *p)


def load(rel):
    with open(path(rel), encoding="utf-8") as fh:
        return json.load(fh)


def save(rel, doc):
    with open(path(rel), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)


try:
    # ------------------------------------------------------------ catalogo
    cat = aisef_ui.design_modes()
    check("catalogo tem os 5 modos", sorted(cat) == sorted(["component", "page", "recreate", "motion", "3d"]), sorted(cat))
    want = {"component": "impeccable", "page": "ui-ux-pro-max", "recreate": "emil-design-eng",
            "motion": "gsap-core", "3d": "img2threejs"}
    check("cada modo aponta para a skill pedida", {m: d["skill"] for m, d in cat.items()} == want)
    check("recreate e 3d exigem referencia", all("reference" in cat[m].get("requires", []) for m in ("recreate", "3d")))
    check("recreate proibe copiar marca e texto", any("NUNCA logo" in u for u in cat["recreate"]["use"]))
    check("todo modo diz uso e evidencia", all(d["use"] and d["evidence"] for d in cat.values()))

    # ------------------------------------------------------------ projeto
    proj = os.path.join(work, "p")
    os.makedirs(proj)
    ap.init(proj, "PRJ-D", "design", "dev")
    ap.activate_agents(proj)
    b = json.loads(json.dumps(aisef_new.EXAMPLES["feature"]))
    b["tasks"][1]["ui_design"] = {"modes": ["page"]}
    aisef_new.cmd_feature(proj, b)
    t11 = load("contracts/tasks/T-011.json")
    check("contrato leva a ui_design do brief", t11.get("ui_design") == {"modes": ["page"]})
    check("fatia sem modo nao ganha ui_design", "ui_design" not in load("contracts/tasks/T-010.json"))
    schema_errs = [f for f in cp.check(path(), HERE).findings if f["rule"] == "SCHEMA"]
    check("contrato com ui_design passa no schema", not schema_errs, schema_errs[:2])
    try:
        import jsonschema
        with open(os.path.join(HERE, "task-contract.schema.v0.1.json"), encoding="utf-8") as fh:
            val = jsonschema.Draft202012Validator(json.load(fh))
        check("schema recusa modo desconhecido", list(val.iter_errors(dict(t11, ui_design={"modes": ["hero"]}))) != [])
        check("schema recusa lista de modos vazia", list(val.iter_errors(dict(t11, ui_design={"modes": []}))) != [])
        check("schema aceita dois modos com referencia",
              list(val.iter_errors(dict(t11, ui_design={"modes": ["recreate", "motion"], "reference": "https://exemplo.test"}))) == [])
        with open(os.path.join(HERE, "design-tokens.schema.v0.1.json"), encoding="utf-8") as fh:
            src = json.load(fh)["properties"]["sources"]["items"]["enum"]
        check("tokens aceitam as fontes novas", {"gsap", "img2threejs", "emil-design-eng"} <= set(src))
    except ImportError:
        print("jsonschema ausente: recusas do schema nao conferidas")

    # ------------------------------------------------------------ pacote de contexto
    pk = aisef_context.build_pack(proj, "T-011", graph=False)
    sk = pk["mandatory"]["ui"]["skills"]
    check("modo page traz so a UI/UX Pro Max", [s["skill"] for s in sk] == ["ui-ux-pro-max"], sk)
    check("o pacote nao traz o texto da skill, so o uso", all(set(s) >= {"use", "installed", "evidence"} and "content" not in s for s in sk))
    check("skill ausente vira aviso no pacote", any("ui-ux-pro-max" in w and "nao esta instalada" in w for w in pk["warnings"]))

    install(os.path.join(HOME, ".claude", "skills"), "ui-ux-pro-max")
    pk = aisef_context.build_pack(proj, "T-011", graph=False)
    check("skill do usuario (~/.claude/skills) conta como instalada", pk["mandatory"]["ui"]["skills"][0]["installed"])
    check("instalada: sem aviso", not any("nao esta instalada" in w for w in pk["warnings"]))

    t = load("contracts/tasks/T-011.json")
    t["ui_design"] = {"modes": ["component", "motion"]}
    save("contracts/tasks/T-011.json", t)
    pk = aisef_context.build_pack(proj, "T-011", graph=False)
    check("dois modos trazem duas skills", [s["skill"] for s in pk["mandatory"]["ui"]["skills"]] == ["impeccable", "gsap-core"])

    install(os.path.join(proj, ".claude", "skills"), "impeccable")
    install(os.path.join(HOME, ".claude", "plugins", "cache", "gsap-skills", "gsap", "1.0.0", "skills"), "gsap-core")
    got = {s["skill"]: s["installed"] for s in aisef_context.build_pack(proj, "T-011", graph=False)["mandatory"]["ui"]["skills"]}
    check("skill do projeto e skill de plugin (cache) contam como instaladas", got == {"impeccable": True, "gsap-core": True}, got)

    t.pop("ui_design")
    save("contracts/tasks/T-011.json", t)
    pk = aisef_context.build_pack(proj, "T-011", graph=False)
    check("sem modo, o pacote fica como antes (skills None, sem aviso de skill)",
          pk["mandatory"]["ui"]["skills"] is None and not any("pede a skill" in w for w in pk["warnings"]))

    # ------------------------------------------------------------ regras
    def rules(ud, status="ready"):
        tt = json.loads(json.dumps(t))
        tt["state"]["status"] = status
        if ud:
            tt["ui_design"] = ud
        rep = cp.Report()
        r5.rules_ui({"project": path(), "tasks": {"T-011": tt}, "reports": [], "rep": rep})
        return [(f["rule"], f["severity"]) for f in rep.findings if f["rule"].startswith("DESIGN-")]

    got = rules({"modes": ["recreate"]})
    check("recreate sem referencia: DESIGN-MODE-REF-MISSING (aviso)", ("DESIGN-MODE-REF-MISSING", "warning") in got, got)
    check("skill ausente: DESIGN-SKILL-ABSENT (aviso, nao erro)", ("DESIGN-SKILL-ABSENT", "warning") in got, got)
    check("nenhuma regra de modo vira erro", all(s == "warning" for _, s in got))
    install(os.path.join(HOME, ".claude", "skills"), "emil-design-eng")
    check("recreate com referencia e skill instalada: limpo", rules({"modes": ["recreate"], "reference": "ref/tela.png"}) == [])
    check("3d sem referencia tambem avisa", ("DESIGN-MODE-REF-MISSING", "warning") in rules({"modes": ["3d"]}))
    check("tarefa entregue nao recebe aviso de modo", rules({"modes": ["3d"]}, status="completed") == [])
    check("sem modo, sem regra de modo", rules(None) == [])

    # ------------------------------------------------------------ doctor (V-01)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hooks"))
    import doctor  # noqa: E402
    check("doctor quieto em projeto sem autoridade de design", doctor.design_skills_advice(proj) is None)
    os.makedirs(path("design"), exist_ok=True)
    with open(path("design", "tokens.json"), "w", encoding="utf-8") as fh:
        fh.write("{}")
    adv = doctor.design_skills_advice(proj) or ""
    check("doctor lista as skills dos modos que faltam", "img2threejs (3d)" in adv and "aisef-tooling" in adv, adv)
    check("doctor nao lista as instaladas", "ui-ux-pro-max" not in adv and "gsap-core" not in adv, adv)

    # ------------------------------------------------------------ agentes gerados
    for role in ("frontend", "implementer"):
        with open(os.path.join(ROOT, "plugins", "aisef", "agents", role + ".md"), encoding="utf-8") as fh:
            txt = fh.read()
        check("prompt do %s usa as skills do pacote (mandatory.ui.skills)" % role, "mandatory.ui.skills" in txt)
    with open(os.path.join(ROOT, "plugins", "aisef", "agents", "frontend.md"), encoding="utf-8") as fh:
        txt = fh.read()
    check("frontend: modo component usa o Impeccable e a Taste fica so em site ou landing page",
          "`component` -> Impeccable" in txt and "Taste so em site ou landing page" in txt and "`component` -> Taste" not in txt)
    cat_c = aisef_ui.design_modes()["component"]
    check("catalogo: component sem Taste como skill nem apoio", cat_c["skill"] == "impeccable" and "design-taste-frontend" not in cat_c["support"])
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gen_agents.py"), "--check"], capture_output=True, text=True)
    check("gen_agents --check continua verde", r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
finally:
    shutil.rmtree(work, ignore_errors=True)

print("\n%d/%d ok" % (total - fails, total))
sys.exit(1 if fails else 0)
