#!/usr/bin/env python3
"""AISEF painel: integridade do log, RTM, resumo de atencao e trabalho por agente, usados pelo build_panel.derive. Separado de build_panel.py pelo limite de 500 linhas; o build_panel reexporta tudo."""
import glob
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit_chain  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I nao poe a pasta do script no path


# ----------------------------------------------------------------------------- integridade do log
def check_integrity(project):
    errors, warnings = [], []
    log_path = os.path.join(project, "audit", "log.jsonl")
    head_path = os.path.join(project, "audit", "head.json")
    log, head = [], None
    signatures_verified = head_verified = False
    if not os.path.exists(log_path):
        warnings.append("sem log de auditoria em audit/log.jsonl")
        status = "warning"
        return log, {"status": status, "signatures_verified": False, "head_verified": False,
                     "errors": errors, "warnings": warnings}
    try:
        log = audit_chain.read_log_dir(os.path.dirname(log_path))  # inclui segmentos arquivados
    except (OSError, ValueError) as exc:
        errors.append("log ilegivel: %s" % exc)
        return [], {"status": "broken", "signatures_verified": False, "head_verified": False,
                    "errors": errors, "warnings": warnings}
    if os.path.exists(head_path):
        try:
            with open(head_path, encoding="utf-8") as fh:
                head = json.load(fh)
        except (OSError, ValueError) as exc:
            errors.append("head ilegivel: %s" % exc)

    keys = {}
    try:
        from cryptography.hazmat.primitives import serialization
        for pem in glob.glob(os.path.join(project, "keys", "*.pem")):
            with open(pem, "rb") as fh:
                keys[os.path.splitext(os.path.basename(pem))[0]] = serialization.load_pem_public_key(fh.read())
    except ImportError:
        warnings.append("biblioteca cryptography ausente: assinaturas nao verificadas")

    if keys and os.path.isdir(os.path.join(project, "audit", "streams")):
        import aisef_streams  # T-05: log por pessoa; cada stream com a propria cadeia, assinaturas e head versionado
        errs, warns = aisef_streams.verify_all(os.path.dirname(os.path.abspath(project)), head_source="project")
        errors.extend(errs)
        warnings.extend(warns)
        signatures_verified = not errs
        head_verified = not errs
    elif keys:
        import audit_signing
        verifier = audit_signing.AuditVerifier(keys)
        errs, warns = verifier.verify(log, head)
        errors.extend(errs)
        warnings.extend(warns)
        signatures_verified = not any("assinatura" in e or "sem assinatura" in e or "key_id" in e or "chave" in e for e in errs)
        head_verified = head is not None and not any(e.startswith("head") or "truncado" in e or "head assinado" in e for e in errs)
    else:
        errors.extend(audit_chain.verify_chain(log))
        warnings.append("sem chaves publicas em keys/: assinaturas e head nao verificados")
    status = "broken" if errors else ("warning" if warnings else "ok")
    return log, {"status": status, "signatures_verified": bool(keys) and signatures_verified and not errors,
                 "head_verified": bool(keys) and head_verified and not errors,
                 "errors": errors, "warnings": warnings}


# ----------------------------------------------------------------------------- derivacao
def rtm_files(task_ids, task_by_id, reports):
    """G-07: arquivos de um requisito, para o filtro "impacto de" (escopo das tarefas e o que os relatorios mudaram)."""
    out = set()
    for tid in task_ids:
        t = task_by_id.get(tid) or {}
        out.update(((t.get("scope") or {}).get("paths_allowed") or []))
        for r in reports:
            if r.get("task_id") != tid:
                continue
            for kind in ("created", "modified", "deleted"):
                for fe in ((r.get("files") or {}).get(kind) or []):
                    p = fe.get("path") if isinstance(fe, dict) else fe
                    if p:
                        out.add(p.replace("\\", "/"))
    return sorted(out)


def attention_summary(project, loaded, log):
    """F-09: o custo de atencao para a tela Agora (mesma conta do metrics: pedidos ao Approval Center mais prompts do
    gateway, por tarefa concluida), mais a 1a validacao e os tokens por tarefa concluida."""
    tasks = loaded.get("tasks", [])
    completed = [t for t in tasks if (t.get("state") or {}).get("status") == "completed"]
    asks = sum(1 for e in log if e.get("event_type") == "tool_used" and (e.get("data") or {}).get("gateway") == "ask")
    requests = len(loaded.get("approvals", []))
    first = {}
    for e in log:
        if e.get("task_id") and e.get("event_type") in ("task_validated", "task_rejected") and e["task_id"] not in first:
            first[e["task_id"]] = e["event_type"] == "task_validated"
    tokens = {}
    try:
        with open(os.path.join(project, "runtime", "usage.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                try:
                    u = json.loads(line)
                except ValueError:
                    continue
                if u.get("task_id") and isinstance(u.get("usage"), dict):
                    tokens[u["task_id"]] = tokens.get(u["task_id"], 0) + sum(
                        int(u["usage"].get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens"))
    except OSError:
        pass
    done_tokens = sorted(tokens[t["task_id"]] for t in completed if t["task_id"] in tokens)
    n = len(completed)
    return {"interruptions": requests + asks, "approval_requests": requests, "gateway_asks": asks,
            "tasks_completed": n,
            "interruptions_per_completed_task": round((requests + asks) / n, 2) if n else None,
            "first_pass_validation_rate": round(sum(first.values()) / len(first), 2) if first else None,
            "tokens_per_completed_task_median": done_tokens[len(done_tokens) // 2] if done_tokens else None}


def report_kind(rp):
    """Papel de um relatorio: validation (validador independente), review (revisor) ou execution (executor da fatia)."""
    rid = rp.get("report_id") or ""
    role = (rp.get("agent") or {}).get("role") or (rp.get("agent") or {}).get("agent_id")
    if role == "validator" or rid.endswith("-VAL"):
        return "validation"
    if "-REV-" in rid or (rp.get("review") and role != "validator"):
        return "review"
    return "execution"


def agent_work(reports):
    """{agent_id: {executed, reviews, validations}}: fatias distintas em que cada agente trabalhou, pelo papel real
    (o contrato da tarefa so registra o executor; revisores e validador aparecem nos relatorios)."""
    seen = {}
    for rp in reports:
        aid = (rp.get("agent") or {}).get("agent_id")
        if not aid or not rp.get("task_id"):
            continue
        key = {"execution": "executed", "review": "reviews", "validation": "validations"}[report_kind(rp)]
        seen.setdefault(aid, {"executed": set(), "reviews": set(), "validations": set()})[key].add(rp["task_id"])
    return {aid: {k: len(v) for k, v in d.items()} for aid, d in seen.items()}


def timeline_detail(e):
    """Detalhe curto de um evento para a linha do tempo: o motivo e o comando de uma negacao/pergunta do gateway."""
    d = e.get("data") or {}
    if e.get("event_type") != "tool_used" or not isinstance(d, dict):
        return None
    parts = [str(d.get("reason") or "").strip(), " ".join(str(d.get("target") or "").split())]
    text = " — ".join(p for p in parts if p)
    return text[:240] or None
