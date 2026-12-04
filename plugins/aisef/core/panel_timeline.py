#!/usr/bin/env python3
"""AISEF painel ao vivo: estado e aceite das features, linha do tempo, Gantt, raias, TDD e ondas. Separado de panel_live.py pelo limite de 500 linhas; o panel_live reexporta tudo."""
import datetime
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


LIFECYCLE = ("delegation", "task_started", "task_resumed", "task_executed", "task_validated", "task_rejected",
             "task_completed", "task_paused")


def _parse(ts):
    try:
        d = datetime.datetime.fromisoformat(ts)
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


# Aceite da feature: o pedido feature_acceptance mais recente (pendente ou decidido) de cada feature.
# Expirado, retirado ou substituido nao conta.
_ACCEPT_LIVE = ("pending", "approved", "rejected", "changes_requested")


def feature_acceptance(approvals):
    """{feature_id: {status, request_id, at}} a partir dos pedidos feature_acceptance em approvals/."""
    out = {}
    for a in approvals or []:
        if a.get("request_type") != "feature_acceptance" or not a.get("feature_id") or a.get("status") not in _ACCEPT_LIVE:
            continue
        at = (a.get("decision") or {}).get("decided_at") or a.get("created_at") or ""
        cur = out.get(a["feature_id"])
        if cur is None or (a.get("created_at") or "") >= cur["created_at"]:
            out[a["feature_id"]] = {"status": a["status"], "request_id": a.get("request_id"), "at": at,
                                    "created_at": a.get("created_at") or ""}
    return out


def feature_status(feature, task_states, acceptance=None):
    """Estado efetivo da feature para o painel: o contrato pode ficar em approved_for_execution depois do aceite.
    accepted = aceite aprovado e todas as fatias encerradas; acceptance_rejected / acceptance_changes_requested =
    aceite recusado ou com alteracoes pedidas; awaiting_acceptance = fatias encerradas, aceite ainda nao decidido."""
    st = (feature.get("state") or {}).get("status")
    if st == "closed":
        return "closed"
    finished = bool(task_states) and all(s in ("completed", "cancelled") for s in task_states)
    acc = (acceptance or {}).get("status")
    if finished and acc == "approved":
        return "accepted"
    if finished and acc == "rejected":
        return "acceptance_rejected"
    if finished and acc == "changes_requested":
        return "acceptance_changes_requested"
    if finished and st in ("approved_for_execution", "in_execution", "awaiting_acceptance"):
        return "awaiting_acceptance"
    if st == "approved_for_execution" and any(s not in ("draft", "ready", "cancelled") for s in task_states):
        return "in_execution"  # o contrato nao muda de estado quando a primeira fatia sai
    return st or "draft"


def _mid(raw):
    return re.sub(r"[^A-Za-z0-9_]", "_", raw)


def _task_rows(log, tasks, now):
    by_task = {}
    for e in log:
        if e["event_type"] in LIFECYCLE and e.get("task_id"):
            by_task.setdefault(e["task_id"], []).append(e)
    title = {t["task_id"]: (t.get("title") or "")[:40] for t in tasks}
    feat = {t["task_id"]: t["feature_id"] for t in tasks}
    status = {t["task_id"]: t["state"]["status"] for t in tasks}
    rows = []
    for tid, evs in by_task.items():
        start = next((_parse(e["timestamp"]) for e in evs if e["event_type"] in ("delegation", "task_started")), None)
        if not start:
            continue
        end = _parse(evs[-1]["timestamp"]) if status.get(tid) in ("completed", "cancelled", "executed", "validated") else now
        if not end or (end - start).total_seconds() < 60:  # barra visivel mesmo para tarefa recem-iniciada
            end = start + datetime.timedelta(minutes=1)
        rows.append((feat.get(tid, "?"), tid, start, end, status.get(tid)))
    return rows


def timeline_rows(log, tasks, now):
    """Linhas {task_id, wave, start, end, state} para a raia de ondas nativa. Onda = delegacoes feitas juntas (ate 120 s)."""
    rows = sorted(_task_rows(log, tasks, now), key=lambda r: r[2])
    out, wave_start, wave = [], None, 0
    for _f, tid, start, end, st in rows:
        if wave_start is None or (start - wave_start).total_seconds() > 120:
            wave, wave_start = wave + 1, start
        out.append({"task_id": tid, "wave": wave, "start": start.isoformat(timespec="seconds"),
                    "end": end.isoformat(timespec="seconds"), "state": st})
    return out


def gantt_mermaid(log, tasks, now):
    rows = _task_rows(log, tasks, now)
    if not rows:
        return None
    fmt = "%Y-%m-%dT%H:%M:%S"
    lines = ["gantt", "  dateFormat YYYY-MM-DDTHH:mm:ss", "  axisFormat %H:%M", "  todayMarker off"]
    for fid in sorted({r[0] for r in rows}):
        lines.append("  section %s" % _mid(fid))
        for _f, tid, start, end, st in sorted((r for r in rows if r[0] == fid), key=lambda r: r[2]):
            tag = {"completed": "done", "in_progress": "active", "rejected": "crit"}.get(st, "")
            label = _mid(tid).replace("_", "-")  # so o ID: a barra fica legivel; o titulo aparece na raia nativa
            lines.append("  %s :%s%s, %s, %s" % (label, tag + ", " if tag else "", _mid(tid),
                                                 start.astimezone().strftime(fmt),
                                                 end.astimezone().strftime(fmt)))
    return "\n".join(lines)


def _lane(evs, st, denied, history=()):
    """Barras e marcadores de uma fatia no tempo, a partir dos eventos de ciclo de vida do log."""
    bars, marks, cur, kind = [], [], None, None
    for e in evs:
        et, ts = e["event_type"], e["timestamp"]
        if et in ("delegation", "task_started", "task_resumed"):
            if cur is None or kind == "fail":
                cur, kind = ts, "run"
        elif et == "task_executed" and cur is not None:
            bars.append({"kind": "done", "start": cur, "end": ts})
            cur, kind = ts, "val"
        elif et == "task_rejected":
            if cur is not None:
                bars.append({"kind": "fail", "start": cur, "end": ts})
            marks.append({"at": ts, "kind": "fail"})
            cur, kind = None, None
        elif et in ("task_validated", "task_completed"):
            if cur is not None and kind in ("run", "val"):
                bars.append({"kind": "done" if kind == "run" else "val", "start": cur, "end": ts})
            if et == "task_completed":
                marks.append({"at": ts, "kind": "done"})
            cur, kind = None, None
        elif et == "approval_requested" and cur is not None:
            bars.append({"kind": kind or "run", "start": cur, "end": ts})
            marks.append({"at": ts, "kind": "you"})
            cur, kind = ts, "you"
        elif et in ("approval_granted", "approval_denied") and kind == "you":
            bars.append({"kind": "you", "start": cur, "end": ts})
            cur, kind = ts, "run"
    if cur is not None and st in ("run", "val", "you"):
        bars.append({"kind": st, "start": cur, "end": None})
    for d in history:  # negacoes antigas ficam no tempo, em tom neutro; so a que ainda pesa fica vermelha
        marks.append({"at": d["at"], "kind": "deny" if denied and d["at"] == denied["at"] else "deny_old"})
    return bars, marks


def tdd_counts(reports):
    """Ciclos de TDD por tarefa, [vermelhos, verdes], somados entre as tentativas do executor. Relatorios sem ciclos
    (revisores, validador, tentativa so de refatoracao) nao zeram a contagem: antes, o ultimo relatorio lido da tarefa
    sobrescrevia tudo com [0, 0] e a coluna TDD do painel mostrava 0/0 em toda fatia revisada."""
    tdd = {}
    for r in reports:
        cyc = (r.get("tdd_evidence") or {}).get("cycles") or []
        if not cyc:
            continue
        acc = tdd.setdefault(r.get("task_id"), [0, 0])
        acc[0] += sum(1 for c in cyc if (c.get("red") or {}).get("exit_code") not in (0, None))
        acc[1] += sum(1 for c in cyc if (c.get("green") or {}).get("exit_code") == 0)
    return tdd


def deny_state(history, evs, st, last_action_at):
    """Negacoes do gateway de uma fatia -> (denied, denials).

    denied: a ultima negacao, so quando ainda pesa: a fatia esta ativa (rodando, validando, esperando voce ou reprovada)
    e nada aconteceu depois dela (nenhum evento de ciclo de vida, nenhuma acao do agente). Em fatia concluida, ou quando
    o agente seguiu adiante, a negacao e historico: vai so em denials {count, last_at, last_text, last_reason}."""
    if not history:
        return None, None
    last = history[-1]
    denials = {"count": len(history), "last_at": last["at"], "last_text": last["text"], "last_reason": last.get("reason") or ""}
    at = _parse(last["at"])
    later = [_parse(e["timestamp"]) for e in evs] + [_parse(last_action_at)]
    moved_on = any(t and at and t > at for t in later)
    relevant = st in ("run", "val", "you", "fail") and not moved_on
    return (dict(last) if relevant else None), denials


_MIN = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)


_MAX = datetime.datetime.max.replace(tzinfo=datetime.timezone.utc)


def feature_waves(loaded, rows, status):
    """Ondas agrupadas por feature, para o mapa na visao "Todas": cada feature com as suas ondas (numeradas dentro da
    feature), a hora do despacho de cada onda e o estado efetivo da feature. Ativas primeiro; aceitas e encerradas no fim."""
    acc = feature_acceptance(loaded.get("approvals"))
    feats = {f["feature_id"]: f for f in loaded.get("features", [])}
    order, groups = [], {}
    for r in rows:
        if r["feature_id"] not in groups:
            order.append(r["feature_id"])
            groups[r["feature_id"]] = []
        groups[r["feature_id"]].append(r)
    out = []
    for fid in order:
        mine = groups[fid]
        f = feats.get(fid) or {"feature_id": fid}
        fst = feature_status(f, [status.get(r["task_id"]) for r in mine], acc.get(fid))
        local = {w: i + 1 for i, w in enumerate(sorted({r["wave"] for r in mine}))}
        waves = []
        for w in sorted(local):
            ts = [r for r in mine if r["wave"] == w]
            starts = [r["started_at"] for r in ts if r["started_at"]]
            waves.append({"wave": local[w], "global_wave": w, "tasks": [r["task_id"] for r in ts],
                          "dispatched_at": min(starts, key=lambda x: _parse(x) or _MAX) if starts else None})
        for r in mine:
            r["feature_wave"] = local[r["wave"]]
        ends = [r["ended_at"] or r["started_at"] for r in mine if r["ended_at"] or r["started_at"]]
        out.append({"feature_id": fid, "title": f.get("title"), "status": fst,
                    "active": fst not in ("accepted", "closed"),
                    "accepted_at": (acc.get(fid) or {}).get("at") if fst == "accepted" else None,
                    "tasks_total": len(mine), "tasks_done": sum(1 for r in mine if r["st"] == "done"),
                    "last_at": max(ends, key=lambda x: _parse(x) or _MIN) if ends else None,
                    "waves": waves})
    out.sort(key=lambda g: not g["active"])  # sort estavel: ativas primeiro, cada grupo na ordem das fatias
    return out
