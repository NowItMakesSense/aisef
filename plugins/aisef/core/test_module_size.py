#!/usr/bin/env python3
"""Regra do repositorio: nenhum modulo do nucleo (core/ e hooks/, fora os testes) passa de 500 linhas."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 500
big = []
for d in (HERE, os.path.join(os.path.dirname(HERE), "hooks")):
    for p in sorted(glob.glob(os.path.join(d, "*.py"))):
        if os.path.basename(p).startswith("test_"):
            continue
        with open(p, encoding="utf-8") as fh:
            n = sum(1 for _ in fh)
        if n > LIMIT:
            big.append("%s: %d linhas" % (os.path.relpath(p, os.path.dirname(HERE)), n))
print("OK    todo modulo do nucleo com ate %d linhas" % LIMIT if not big else "FALHA modulos acima de %d linhas:\n  %s" % (LIMIT, "\n  ".join(big)))
print("\n1 testes, %d falhas" % (1 if big else 0))
sys.exit(1 if big else 0)
