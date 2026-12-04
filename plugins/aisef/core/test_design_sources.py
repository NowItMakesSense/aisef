#!/usr/bin/env python3
"""Testes da R-01 (0.20): catalogo de fontes de referencia visual coerente e seguro."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


with open(os.path.join(HERE, "design-sources.v0.1.json"), encoding="utf-8") as fh:
    cat = json.load(fh)
src = cat["sources"]
KINDS = {"reference_gallery", "component_registry", "capture", "design_to_code", "art_direction"}
STATUS = {"default", "default_with_review", "to_verify", "optional", "optional_paid"}
NEED = ("id", "name", "kind", "status", "cost", "auth", "install", "data_flow", "delivers", "risk", "source")
check("toda fonte tem os campos obrigatorios", all(all(s.get(k) for k in NEED) for s in src),
      [s["id"] for s in src if not all(s.get(k) for k in NEED)])
check("tipos e situacoes conhecidos", all(s["kind"] in KINDS and s["status"] in STATUS for s in src))
check("ids unicos", len({s["id"] for s in src}) == len(src))
paid = [s for s in src if any(w in s["cost"].lower() for w in ("plano", "assento", "chave", "pago"))]
check("toda fonte paga ou com chave e opcional, nunca padrao", paid and all(s["status"].startswith("optional") for s in paid),
      [s["id"] for s in paid])
eps = [s["endpoint"] for s in src if s.get("endpoint")]
check("nenhum endpoint repetido", len(eps) == len(set(eps)))
check("endpoints remotos so por https", all(e.startswith("https://") for e in eps))
check("todo vetado tem motivo", cat["vetoed"] and all(v.get("reason") for v in cat["vetoed"]))
check("ha captura gratis padrao (o caminho sem MCP pago)",
      any(s["kind"] == "capture" and s["status"] == "default" and s["cost"] == "free" for s in src))
check("ha galeria de referencia (mesmo que a verificar)", any(s["kind"] == "reference_gallery" for s in src))
check("fonte a verificar ainda nao tem verified_at", all(not s.get("verified_at") for s in src if s["status"] == "to_verify"))
check("registry que injeta codigo avisa para revisar o diff",
      all("diff" in s["risk"] for s in src if s["kind"] == "component_registry"))
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
