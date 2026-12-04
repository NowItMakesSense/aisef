#!/usr/bin/env python3
"""AISEF design_review (R-12, 0.20): o gosto do usuario volta para os tokens.

Junta, de todas as fatias de UI, as propostas fora dos tokens (.aisef/reports/ui/*/proposals.json) e o que o usuario
disse nas previas (.aisef/reports/ui/*/taste.json: nota de 1 a 5 e aspectos). O gatilho `design_review_due` dispara
quando, desde a ultima aprovacao dos tokens:
  - houve 3 ou mais propostas fora dos tokens; ou
  - o mesmo aspecto apareceu em 2 ou mais decisoes ("cor apagada", "muito denso"); ou
  - a media das notas de beleza (com pelo menos 2 notas) ficou abaixo de 3.
A acao leva a aisef-design com o resumo, para propor a versao nova dos tokens (architecture_decision do usuario).

    python -I design_review.py --project .      (mostra o resumo e se o gatilho esta ativo)
"""
import argparse
import datetime
import glob
import json
import os
import sys

MIN_PROPOSALS, MIN_REPEAT, MAX_MEAN, MIN_RATINGS = 3, 2, 3.0, 2


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _when(text):
    try:
        d = datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def summary(project):
    root = os.path.join(os.path.abspath(project), ".aisef")
    tokens = _load(os.path.join(root, "design", "tokens.json"), {}) or {}
    since = _when((tokens.get("approval") or {}).get("approved_at") or "")
    proposals, ratings, aspects = [], [], {}
    for d in sorted(glob.glob(os.path.join(root, "reports", "ui", "*"))):
        tid = os.path.basename(d)
        pp = os.path.join(d, "proposals.json")
        if os.path.isfile(pp):
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(pp), datetime.timezone.utc)
            if since is None or mtime > since:
                proposals += [{"task_id": tid, "text": p if isinstance(p, str) else json.dumps(p, ensure_ascii=False)}
                              for p in _load(pp, []) or []]
        for t in _load(os.path.join(d, "taste.json"), []) or []:
            at = _when(t.get("at") or "")
            if since is not None and at is not None and at <= since:
                continue
            if t.get("rating") is not None:
                ratings.append(t["rating"])
            for a in t.get("aspects") or []:
                k = " ".join(a.lower().split())
                aspects.setdefault(k, []).append(tid)
    mean = round(sum(ratings) / len(ratings), 2) if ratings else None
    repeated = {k: v for k, v in aspects.items() if len(v) >= MIN_REPEAT}
    reasons = []
    if len(proposals) >= MIN_PROPOSALS:
        reasons.append("%d propostas fora dos tokens" % len(proposals))
    if repeated:
        reasons.append("aspectos repetidos: %s" % ", ".join("%s (%dx)" % (k, len(v)) for k, v in sorted(repeated.items())))
    if mean is not None and len(ratings) >= MIN_RATINGS and mean < MAX_MEAN:
        reasons.append("nota media de beleza %.1f (de %d previas)" % (mean, len(ratings)))
    return {"proposals": proposals, "ratings": ratings, "mean_rating": mean, "repeated_aspects": repeated,
            "since": (tokens.get("approval") or {}).get("approved_at"), "due": bool(reasons), "reasons": reasons}


def due(project):
    """Acao `design_review_due` para o next, ou None. E decisao do usuario: os tokens so mudam por architecture_decision."""
    s = summary(project)
    if not s["due"]:
        return None
    return {"kind": "design_review_due", "reasons": s["reasons"], "user_decision": True,
            "hint": "leve a aisef-design: proponha a versao nova dos tokens a partir das propostas e do que o usuario disse nas "
                    "previas (python -I <CORE>/design_review.py --project .) e peca a decisao (architecture_decision)"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    s = summary(a.project)
    if a.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print("revisao dos tokens: %s" % ("SIM (" + "; ".join(s["reasons"]) + ")" if s["due"] else "nao (nada acumulado)"))
        for p in s["proposals"]:
            print("  proposta %s: %s" % (p["task_id"], p["text"]))
        for k, v in sorted(s["repeated_aspects"].items()):
            print("  aspecto repetido: %s em %s" % (k, ", ".join(v)))
        if s["mean_rating"] is not None:
            print("  nota media: %.1f (%d previas)" % (s["mean_rating"], len(s["ratings"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
