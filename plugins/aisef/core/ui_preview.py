#!/usr/bin/env python3
"""AISEF ui_preview (P-03, P-04 e P-05 da 0.19): o "antes" da fatia de UI, a previa para o usuario aprovar e o
pedido de mudanca como retrabalho rastreado.

    python -I ui_preview.py snapshot --project . --task T-012 --base http://127.0.0.1:5173   (antes da 1a edicao)
    python -I ui_preview.py build    --project . --task T-012                                (depois da sonda)
    python -I ui_preview.py request  --project . --task T-012                                (pedido ui_preview)
    python -I ui_preview.py verify   --project . --task T-012

O snapshot grava .aisef/reports/ui/<T>/before/ (375, 768 e 1440 px, com hash; rota que ainda nao existe sai como
"tela nova"). A previa (.aisef/reports/ui/<T>/preview/index.html, offline) junta antes x depois por rota e largura, o
pior caso (.aisef/reports/ui/<T>/stress/*.png), o diff resumido, o resumo da sonda, as propostas fora dos tokens
(.aisef/reports/ui/<T>/proposals.json, lista de textos) e, a partir da 2a tentativa, a anterior e o pedido do usuario.
As imagens sao copiadas para preview/img/ e o manifesto guarda o hash de cada uma e o de cada arquivo mudado: a
aprovacao vale para aquele manifesto, e mudar captura ou codigo depois a invalida (UI-PREVIEW-UNAPPROVED).
So o usuario aprova (Approval Center, tipo ui_preview); o agente nunca. Pedir mudanca volta a fatia para in_progress
com tentativa nova, e o comentario chega ao proximo pacote de contexto (mandatory.ui.feedback).
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ui_probe_io import routes_from_task, sha256  # noqa: E402
import ui_preview_html  # noqa: E402

WIDTHS = (375, 768, 1440)


def ui_dir(project, tid):
    return os.path.join(os.path.abspath(project), ".aisef", "reports", "ui", tid)


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------- P-03: o antes
def route_exists(url):
    """True se a rota responde; False se responde 404/410 (tela nova). Servidor fora do ar e erro, nao tela nova."""
    if not url.startswith("http"):
        return True
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status < 400
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return False
        return True
    except (urllib.error.URLError, OSError) as e:
        raise SystemExit("a UI nao responde em %s (%s): suba a aplicacao antes do snapshot" % (url, e))


def snapshot(project, tid, base=None, widths=WIDTHS, force=False, chrome=None):
    import cdp_client as cdp
    from ui_probe import Probe
    out = os.path.join(ui_dir(project, tid), "before")
    if os.path.isfile(os.path.join(out, "manifest.json")) and not force:
        raise SystemExit("%s ja tem o antes (%s): ele e tirado uma vez, antes da primeira edicao (--force para refazer)" % (tid, out))
    shutil.rmtree(out, ignore_errors=True)
    routes, _ign, _ = routes_from_task(project, tid, base)
    man = {"task_id": tid, "taken_at": _now(), "widths": list(widths), "git_head": _git(project, "rev-parse", "HEAD").strip() or None,
           "routes": []}
    live = [r for r in routes if route_exists(r["url"])]
    for r in routes:
        man["routes"].append({"name": r["name"], "url": r["url"], "new": r not in live, "shots": []})
    if live:
        with cdp.Browser(chrome) as b:
            pr = Probe(b.page(), out)
            for r in live:
                rec = next(x for x in man["routes"] if x["name"] == r["name"])
                for w in widths:
                    pr.viewport(w)
                    pr.load(dict(r, setup=[]))
                    rec["shots"].append(dict(pr.shot("%s-w%d" % (r["name"], w)), width=w))
    _write(os.path.join(out, "manifest.json"), man)
    return man


# ---------------------------------------------------------------------------- diff resumido
def _git(project, *args):
    try:
        return subprocess.run(["git", "-C", os.path.abspath(project)] + list(args), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def in_scope(path, globs):
    import fnmatch
    return not globs or any(fnmatch.fnmatch(path, g) or path == g or path.startswith(g.rstrip("/*") + "/") for g in globs)


def changed_files(project, diff_base, globs=None):
    """[{path, added, removed}] do que mudou desde diff_base (fora de .aisef/), mais os arquivos novos nao rastreados.
    Com globs (scope.paths_allowed da tarefa), so o que esta no escopo: outro trabalho sem commit na mesma pasta nao
    entra na previa (achado no piloto P-07)."""
    out = []
    for line in _git(project, "diff", "--numstat", diff_base, "--", ".", ":(exclude).aisef").splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            out.append({"path": parts[2], "added": int(parts[0]) if parts[0].isdigit() else 0,
                        "removed": int(parts[1]) if parts[1].isdigit() else 0})
    for p in _git(project, "ls-files", "--others", "--exclude-standard", "--", ".", ":(exclude).aisef").splitlines():
        if p.strip():
            n, binary = 0, False
            try:
                with open(os.path.join(project, p), "rb") as fh:
                    head = fh.read(8192)
                    binary = b"\x00" in head   # fonte, imagem: nao tem linhas
                    if not binary:
                        fh.seek(0)
                        n = sum(1 for _ in fh)
            except OSError:
                pass
            out.append(dict({"path": p, "added": n, "removed": 0, "new": True}, **({"binary": True} if binary else {})))
    return sorted((x for x in out if in_scope(x["path"], globs)), key=lambda x: x["path"])


def content_hash(project, files):
    """Hash do conteudo atual dos arquivos mudados: sobrevive a commit, muda se o codigo mudar depois da previa."""
    h = hashlib.sha256()
    for f in sorted(x["path"] for x in files):
        p = os.path.join(project, f)
        h.update(f.encode("utf-8") + b"\0" + (sha256(p).encode() if os.path.isfile(p) else b"deleted") + b"\n")
    return h.hexdigest()


# ---------------------------------------------------------------------------- P-04: a previa
def _copy(src, dst_dir, name):
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, name)
    shutil.copyfile(src, dst)
    return "img/" + name


def build(project, tid, diff_base=None):
    root = ui_dir(project, tid)
    probe = _load(os.path.join(root, "probe", "report.json"))
    if not probe:
        raise SystemExit("%s sem a sonda (%s): rode ui_probe.py run --project . --task %s antes da previa"
                         % (tid, os.path.join(root, "probe", "report.json"), tid))
    task = _load(os.path.join(os.path.abspath(project), ".aisef", "contracts", "tasks", tid + ".json"), {})
    pdir, hist = os.path.join(root, "preview"), os.path.join(root, "preview-history")
    prev = _load(os.path.join(pdir, "manifest.json"))
    attempt = ((task.get("state") or {}).get("attempt")) or 1
    if prev and prev.get("attempt", 1) < attempt:   # P-05: tentativa nova; a anterior vai inteira para o historico
        dst = os.path.join(hist, "attempt-%d" % prev.get("attempt", 1))
        shutil.rmtree(dst, ignore_errors=True)
        shutil.move(pdir, dst)
    else:   # mesma tentativa: refaz por cima (o executor corrigiu antes de pedir a aprovacao)
        prev = _load(os.path.join(hist, "attempt-%d" % (attempt - 1), "manifest.json")) if attempt > 1 else None
    shutil.rmtree(pdir, ignore_errors=True)
    img = os.path.join(pdir, "img")
    before = _load(os.path.join(root, "before", "manifest.json"))
    diff_base = diff_base or (before or {}).get("git_head") or _git(project, "rev-parse", "HEAD").strip() or "HEAD"
    rows = []
    for r in probe.get("routes") or []:
        b = next((x for x in (before or {}).get("routes", []) if x["name"] == r["name"]), None)
        for w in WIDTHS:
            after = next((s for s in probe.get("shots", []) if s.get("route") == r["name"] and str(s.get("width")) == str(w)), None)
            bs = next((s for s in (b or {}).get("shots", []) if s.get("width") == w), None)
            row = {"route": r["name"], "width": w, "before": None, "after": None,
                   "before_note": "tela nova" if b and b.get("new") else (None if bs else "antes nao capturado")}
            if bs:
                row["before"] = _copy(os.path.join(root, "before", bs["path"]), img, "antes-%s-w%d.png" % (r["name"], w))
            if after:
                row["after"] = _copy(os.path.join(root, "probe", after["path"]), img, "depois-%s-w%d.png" % (r["name"], w))
            import ui_consistency   # R-14: rota que outra fatia ja aprovou mostra a base aprovada
            base = ui_consistency.baseline_for(project, r["name"], w, exclude_task=tid)
            if base:
                row["baseline"] = _copy(base["path"], img, "base-%s-w%d.png" % (r["name"], w))
                row["baseline_task"] = base["task_id"]
            if row["after"] or row["before"]:
                rows.append(row)
    stress = []
    sdir = os.path.join(root, "stress")
    for n in sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []:
        if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            stress.append(_copy(os.path.join(sdir, n), img, "pior-" + n))
    files = changed_files(project, diff_base, (task.get("scope") or {}).get("paths_allowed"))
    proposals = _load(os.path.join(root, "proposals.json"), []) or []
    feedback = _load(os.path.join(root, "feedback.json"), []) or []
    previous = None
    if prev:
        previous = {"attempt": prev.get("attempt", 1), "index": "../preview-history/attempt-%d/index.html" % prev.get("attempt", 1),
                    "after": [("../preview-history/attempt-%d/" % prev.get("attempt", 1)) + r["after"] for r in prev.get("rows", []) if r.get("after")]}
    refs = []   # R-11 (0.20): a referencia ao lado do depois
    import ui_reference
    for scope in (tid, None):
        for r in ui_reference.load(project, scope)["references"]:
            sh = next((x for x in r["shots"] if x.get("width") in (1440, None)), None)
            if sh:
                refs.append({"name": r["name"], "why": r["why"], "url": r.get("url"),
                             "img": _copy(os.path.join(ui_reference.ref_dir(project, scope), sh["path"]), img,
                                          "ref-%s%s" % (r["name"], os.path.splitext(sh["path"])[1]))})
    import ui_moodboard
    sk = ui_moodboard.decision(project, tid)
    if sk and sk.get("file") and os.path.isfile(os.path.join(root, "sketch", sk["file"])):
        sk = dict(sk, href="../sketch/" + sk["file"])
    sev = {}
    for f in probe.get("findings") or []:
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
    man = {"task_id": tid, "attempt": attempt, "generated_at": _now(), "diff_base": diff_base, "rows": rows, "stress": stress,
           "changed": files, "code_sha256": content_hash(project, files), "proposals": proposals, "feedback": feedback,
           "previous": previous, "probe": {"findings": sev, "worst": (probe.get("summary") or {}).get("worst"),
                                           "board": "../verify/board.html" if os.path.isfile(os.path.join(root, "verify", "board.html")) else None,
                                           "report": "../probe/report.json"},
           "references": refs, "sketch": sk, "critique": critique(project, tid), "files": {}}
    for dp, _d, fs in os.walk(img):
        for n in fs:
            man["files"]["img/" + n] = sha256(os.path.join(dp, n))
    _write(os.path.join(pdir, "manifest.json"), man)
    with open(os.path.join(pdir, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(ui_preview_html.render(man, task))
    return man


def manifest_sha(project, tid):
    p = os.path.join(ui_dir(project, tid), "preview", "manifest.json")
    return sha256(p) if os.path.isfile(p) else None


def verify(project, tid):
    """Problemas da previa (vazia = intacta): manifesto ausente, imagem alterada, codigo mudado depois da previa."""
    pdir = os.path.join(ui_dir(project, tid), "preview")
    man = _load(os.path.join(pdir, "manifest.json"))
    if not man:
        return ["previa ausente (%s)" % os.path.join(pdir, "manifest.json")]
    out = []
    for rel, h in man.get("files", {}).items():
        p = os.path.join(pdir, rel)
        if not os.path.isfile(p):
            out.append("%s: captura sumiu" % rel)
        elif sha256(p) != h:
            out.append("%s: captura alterada depois da previa" % rel)
    if content_hash(project, man.get("changed") or []) != man.get("code_sha256"):
        out.append("o codigo da fatia mudou depois da previa: gere a previa de novo e peca nova aprovacao")
    return out


# ---------------------------------------------------------------------------- Approval Center
def request(project, tid):
    import aisef_project as ap
    man = _load(os.path.join(ui_dir(project, tid), "preview", "manifest.json"))
    if not man:
        raise SystemExit("%s sem previa: rode ui_preview.py build --project . --task %s" % (tid, tid))
    probs = verify(project, tid)
    if probs:
        raise SystemExit("previa nao confere, gere de novo: " + "; ".join(probs))
    task = _load(os.path.join(os.path.abspath(project), ".aisef", "contracts", "tasks", tid + ".json"))
    cfg = ap.load_config(project)
    rid = "UIP-%s-%d" % (tid, man["attempt"])
    n_rev = 1
    while os.path.exists(os.path.join(ap.aisef_dir(project), "approvals", rid + ".json")):
        n_rev += 1
        rid = "UIP-%s-%d-r%d" % (tid, man["attempt"], n_rev)
    old = latest_request(ap.aisef_dir(project), tid)
    path = ".aisef/reports/ui/%s/preview/index.html" % tid
    n = len(man["changed"])
    draft = {"schema_version": "0.1.0", "request_id": rid, "request_type": "ui_preview", "status": "pending",
             "title": "Previa da UI de %s (tentativa %d)" % (tid, man["attempt"]),
             "summary": "Veja a previa em %s: antes e depois por largura, pior caso, %d arquivo(s) mudado(s), resumo da sonda e "
                        "%d proposta(s) fora dos tokens. Aprovar libera a validacao; pedir mudanca volta a fatia ao executor."
                        % (path, n, len(man["proposals"])),
             "requested_by": {"type": "orchestrator", "id": "orchestrator"}, "project_id": cfg["project_id"],
             "feature_id": task["feature_id"], "task_id": tid, "created_at": ap.now_iso(), "expires_at": ap.iso_in(days=30),
             "ui_preview": {"path": path, "manifest_sha256": manifest_sha(project, tid), "attempt": man["attempt"],
                            "proposals": [p if isinstance(p, str) else json.dumps(p, ensure_ascii=False) for p in man["proposals"]]},
             "presented": {"impact": "Interface da fatia %s: %d arquivo(s) mudado(s)" % (tid, n), "evidence_ids": [],
                           "files": [{"path": f["path"], "change": "created" if f.get("new") else "modified",
                                      "lines_added": f["added"], "lines_removed": f["removed"]} for f in man["changed"]]},
             "risk": _risk(man), "blocks": {"blocked_task_ids": [tid], "independent_work_continues": True},
             "policy_version": "0.1.0", "audit": {"requested_event_ref": "events/pending"}}
    tmp = os.path.join(ui_dir(project, tid), "preview", "request-draft.json")
    _write(tmp, draft)
    try:
        req, _ev = ap.request(project, tmp)
    finally:
        os.remove(tmp)
    if old and old.get("status") == "pending":   # a previa foi refeita: o pedido antigo nao vale mais (piloto P-07)
        opath = os.path.join(ap.aisef_dir(project), "approvals", old["request_id"] + ".json")
        old.update(status="superseded", superseded_by=rid)
        ap.write_json(opath, old)
    return req


def _risk(man):
    """R-11: risco medio quando ha proposta fora dos tokens ou o critico deu WARNING; baixo nos outros casos."""
    items = [{"description": "proposta fora dos tokens: %s" % p, "severity": "medium"} for p in man.get("proposals") or []]
    if (man.get("critique") or {}).get("verdict") == "WARNING":
        items.append({"description": "o design-critic aprovou com ressalvas: %s" % "; ".join((man["critique"].get("fixes") or [])[:3]),
                      "severity": "medium"})
    return {"level": "medium" if items else "low", "items": items}


def latest_request(aisef, tid):
    """Ultimo pedido ui_preview da tarefa (aisef = pasta .aisef)."""
    import glob
    best = None
    for p in glob.glob(os.path.join(aisef, "approvals", "*.json")):
        a = _load(p)
        if isinstance(a, dict) and a.get("request_type") == "ui_preview" and a.get("task_id") == tid:
            key = ((a.get("ui_preview") or {}).get("attempt", 0), a.get("created_at") or "", a.get("status") != "superseded")
            if best is None or key >= best[0]:
                best = (key, a)
    best = best and best[1]
    return best


def on_decision(project, req):
    """Chamado pelo decide: pedido de mudanca vira retrabalho (P-05). Aprovar nao muda o contrato: o check confere."""
    dec = req.get("decision") or {}
    if dec.get("rating") is not None or dec.get("aspects"):   # R-11/R-12: o gosto fica registrado, aprovando ou nao
        tpath = os.path.join(ui_dir(project, req["task_id"]), "taste.json")
        taste = _load(tpath, []) or []
        taste.append({"request_id": req["request_id"], "attempt": (req.get("ui_preview") or {}).get("attempt", 1),
                      "status": req.get("status"), "rating": dec.get("rating"), "aspects": dec.get("aspects") or [],
                      "at": dec.get("decided_at")})
        _write(tpath, taste)
    if req.get("status") == "approved":   # R-14: a tela aprovada vira a base da rota
        import ui_consistency
        ui_consistency.record_baseline(project, req["task_id"])
    if req.get("status") != "changes_requested":
        return
    import aisef_project as ap
    tid = req["task_id"]
    fb_path = os.path.join(ui_dir(project, tid), "feedback.json")
    fb = _load(fb_path, []) or []
    fb.append({"attempt": (req.get("ui_preview") or {}).get("attempt", 1), "request_id": req["request_id"],
               "note": (req.get("decision") or {}).get("note") or "", "at": (req.get("decision") or {}).get("decided_at")})
    _write(fb_path, fb)
    tpath = os.path.join(ap.aisef_dir(project), "contracts", "tasks", tid + ".json")
    task = _load(tpath)
    st = task.setdefault("state", {})
    st["attempt"] = max(st.get("attempt") or 1, fb[-1]["attempt"]) + 1
    st["status"] = "in_progress"
    ap.write_json(tpath, task)
    ap.append(project, {"event_type": "task_rejected", "actor": {"type": "user", "id": "user"}, "feature_id": task["feature_id"],
                        "task_id": tid, "summary": "%s: mudanca pedida na previa de UI (tentativa %d): %s"
                        % (tid, fb[-1]["attempt"], fb[-1]["note"][:200]),
                        "data": {"ui_preview": req["request_id"], "attempt": st["attempt"]}})
    ap.append(project, {"event_type": "task_resumed", "actor": {"type": "orchestrator", "id": "orchestrator"},
                        "feature_id": task["feature_id"], "task_id": tid,
                        "summary": "%s volta ao executor, tentativa %d, com o pedido do usuario" % (tid, st["attempt"])})


def gate(project, task):
    """P-04 no modo continuo: fatia de UI executada so vai a validacao com a previa aprovada e intacta. Devolve a acao
    de decisao do usuario (o agente nunca aprova) ou None para seguir. Vale para fatia com ui_behavior."""
    import aisef_ui
    if not aisef_ui.is_ui(task) or not task.get("ui_behavior"):
        return None
    tid = task["task_id"]
    crit = critique(project, tid)   # R-10 (0.20): o critico de design julga antes de o usuario ver
    if not crit or crit.get("verdict") not in ("APPROVE", "WARNING"):
        blocked = crit and crit.get("verdict") == "BLOCK"
        return {"kind": "ui_critique", "task_id": tid, "feature_id": task.get("feature_id"), "user_decision": False,
                "hint": ("o design-critic deu BLOCK: devolva ao executor com as correcoes de critique.json (fixes) como nova tentativa"
                         if blocked else "dispare o agente design-critic (so le) sobre as capturas da sonda, as referencias e o esboco"),
                "critique": ".aisef/reports/ui/%s/critique.json" % tid, "agent": "design-critic"}
    sha = manifest_sha(project, tid)
    req = latest_request(os.path.join(os.path.abspath(project), ".aisef"), tid) if sha else None
    if sha and req and req.get("status") == "approved" and (req.get("ui_preview") or {}).get("manifest_sha256") == sha             and not verify(project, tid):
        return None
    if not sha:
        hint, cmd = "gere a previa (a sonda ja rodou)", "python -I <CORE>/ui_preview.py build --project . --task %s" % tid
    elif not req or req.get("status") != "pending" or (req.get("ui_preview") or {}).get("manifest_sha256") != sha:
        hint, cmd = "abra o pedido e mostre a previa ao usuario", "python -I <CORE>/ui_preview.py request --project . --task %s" % tid
    else:
        return {"kind": "ui_preview", "task_id": tid, "pending_request": req["request_id"]}
    return {"kind": "ui_preview", "task_id": tid, "feature_id": task.get("feature_id"), "hint": hint, "cmd": cmd,
            "preview": ".aisef/reports/ui/%s/preview/index.html" % tid, "user_decision": True}


def critique(project, tid):
    """Parecer do design-critic (R-10): {verdict, scores, fixes, proposals, report_id} ou None."""
    return _load(os.path.join(ui_dir(project, tid), "critique.json"))


def feedback(project, tid):
    return _load(os.path.join(ui_dir(project, tid), "feedback.json"), []) or []


def main(argv=None):
    ap_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument("command", choices=["snapshot", "build", "request", "verify"])
    ap_.add_argument("--project", default=".")
    ap_.add_argument("--task", required=True)
    ap_.add_argument("--base")
    ap_.add_argument("--diff-base")
    ap_.add_argument("--force", action="store_true")
    a = ap_.parse_args(argv)
    if a.command == "snapshot":
        man = snapshot(a.project, a.task, a.base, force=a.force)
        print("antes de %s: %s" % (a.task, ", ".join("%s%s" % (r["name"], " (tela nova)" if r["new"] else "") for r in man["routes"])))
    elif a.command == "build":
        man = build(a.project, a.task, a.diff_base)
        print("previa de %s (tentativa %d): %s" % (a.task, man["attempt"], os.path.join(ui_dir(a.project, a.task), "preview", "index.html")))
    elif a.command == "request":
        req = request(a.project, a.task)
        print("pedido %s pendente: mostre a previa ao usuario (%s)" % (req["request_id"], req["ui_preview"]["path"]))
    else:
        probs = verify(a.project, a.task)
        print("previa intacta" if not probs else "\n".join(probs))
        return 1 if probs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
