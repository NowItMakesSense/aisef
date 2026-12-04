#!/usr/bin/env python3
"""Testes da R-03 (0.20): captura de referencia visual por URL local ou print, com hash e sem abrir site remoto
sem permissao explicita."""
import functools
import http.server
import os
import shutil
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp_client as cdp  # noqa: E402
import ui_reference as ur  # noqa: E402

work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
fails = total = 0


def check(name, cond, extra=None):
    global fails, total
    total += 1
    print(("OK    " if cond else "FALHA ") + name + ("" if cond or extra is None else "  -> %s" % (extra,)))
    fails += not cond


def raises(fn):
    try:
        fn()
    except SystemExit as e:
        return str(e)
    return None


proj = os.path.join(work, "p")
os.makedirs(os.path.join(proj, ".aisef"))
png = os.path.join(work, "print do painel.png")
with open(png, "wb") as fh:
    fh.write(b"\x89PNG\r\n\x1a\n" + b"1" * 40)

msg = raises(lambda: ur.add(proj, "ritmo", task="T-1", url="https://example.com/"))
check("site remoto sem --allow-remote: recusado, nada gravado", msg and "allow-remote" in msg
      and not os.path.exists(os.path.join(ur.ref_dir(proj, "T-1"), "manifest.json")))
check("sem motivo (--why): recusado", "why" in (raises(lambda: ur.add(proj, "", task="T-1", image=png)) or ""))
r = ur.add(proj, "densidade da lista", image=png)
check("print colado vira referencia do projeto com hash", r["name"] == "print-do-painel" and r["shots"][0]["sha256"]
      and os.path.isfile(os.path.join(ur.ref_dir(proj), r["shots"][0]["path"])))
check("nome repetido e recusado", "ja existe" in (raises(lambda: ur.add(proj, "outra", image=png)) or ""))
check("verify: intactas", ur.verify(proj) == [])
with open(os.path.join(ur.ref_dir(proj), r["shots"][0]["path"]), "ab") as fh:
    fh.write(b"x")
check("verify: captura alterada e acusada", ur.verify(proj) and "alterada" in ur.verify(proj)[0])
_orig = ur.capture_url


def _boom(url, out, name, widths=ur.WIDTHS, chrome=None):
    os.makedirs(os.path.join(out, "shots"), exist_ok=True)
    open(os.path.join(out, "shots", "%s-w375.png" % name), "wb").write(b"meia captura")
    raise TimeoutError("timed out")


ur.capture_url = _boom
msg = raises(lambda: ur.add(proj, "lento", task="T-9", url="http://127.0.0.1:9/x", name="lento"))
ur.capture_url = _orig
check("timeout no meio da captura: mensagem clara, sem captura orfa nem entrada no manifesto",
      msg and "nada foi gravado" in msg and not os.path.exists(os.path.join(ur.ref_dir(proj, "T-9"), "shots", "lento-w375.png"))
      and not ur.load(proj, "T-9")["references"], msg)
check("formato de imagem nao aceito", "formato" in (raises(lambda: ur.add(proj, "x", image=os.path.join(work, "a.gif"))) or ""))

if not cdp.find_chrome():
    print("Chrome nao encontrado: captura de URL pulada")
else:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(HERE, "fixtures", "ui")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/reflow_ok.html" % srv.server_port
    r = ur.add(proj, "hierarquia do titulo", task="T-1", url=url, name="local")
    check("URL local: capturas em 375, 768 e 1440 com hash", [s["width"] for s in r["shots"]] == [375, 768, 1440]
          and all(os.path.isfile(os.path.join(ur.ref_dir(proj, "T-1"), s["path"])) for s in r["shots"]))
    check("lista da fatia traz a referencia", [x["name"] for x in ur.load(proj, "T-1")["references"]] == ["local"])
    srv.shutdown()

shutil.rmtree(work, ignore_errors=True)
print("\n%d testes, %d falhas" % (total, fails))
sys.exit(1 if fails else 0)
