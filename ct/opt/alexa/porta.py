#!/usr/bin/env python3
"""Porta da Alexa: recebe os pedidos da skill, so da Amazon e so da nossa skill, e passa para o Quiron.
Quem leva ate a internet, com HTTPS, e o Nginx Proxy Manager da casa: so o endereco dele (ALEXA_DE) e atendido. Nao grava o que foi dito."""
import collections
import datetime
import http.server
import json
import os
import re
import sys
import threading
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assinatura  # noqa: E402
from quiron import Comodos, Quiron  # noqa: E402
from skill import Skill, aviso_de  # noqa: E402

E = os.environ.get
SKILL, PORTA, AGE = E("ALEXA_SKILL_ID", ""), int(E("ALEXA_PORTA", "8099")), E("ALEXA_AGE", "0") == "1"      # sem ALEXA_AGE=1 so ensaia
DE = {x.strip() for x in E("ALEXA_DE", "").split(",") if x.strip()}      # vazio = so dentro da propria caixinha
DADOS = E("STATE_DIRECTORY", "/var/lib/caixinha-alexa")
MAIOR, FOLGA, JUNTOS = 65536, 150, 4      # bytes; segundos de diferenca que a Amazon permite; pedidos ao mesmo tempo


def instante(e):
    """Enquanto o Quiron pensa, a Alexa diz isto. Nao aumenta o prazo dela."""
    s = (e.get("context") or {}).get("System") or {}
    if not re.fullmatch(r"https://api(\.eu|\.fe)?\.amazonalexa\.com", s.get("apiEndpoint") or "") or not s.get("apiAccessToken"):
        return
    q = urllib.request.Request(s["apiEndpoint"] + "/v1/directives", method="POST", headers={"Authorization": "Bearer " + s["apiAccessToken"], "Content-Type": "application/json"},
                               data=json.dumps({"header": {"requestId": e["request"]["requestId"]}, "directive": {"type": "VoicePlayer.Speak", "speech": aviso_de(e["request"])}}).encode())

    def f():
        try:
            urllib.request.urlopen(q, timeout=3).close()
        except OSError as x:
            print("instante", type(x).__name__, type(getattr(x, "reason", None)).__name__, flush=True)
    threading.Thread(target=f, daemon=True).start()


class Guarda:
    """Da nossa skill, de agora e uma vez so."""
    def __init__(self, skill):
        self.skill, self.vistos, self.trava = skill, collections.OrderedDict(), threading.Lock()

    def __call__(self, e):
        ids = {((e.get("session") or {}).get("application") or {}).get("applicationId"), (((e.get("context") or {}).get("System") or {}).get("application") or {}).get("applicationId")} - {None}
        if not self.skill or ids != {self.skill}:
            raise assinatura.Falsa("outra skill")
        q = e.get("request") or {}
        try:
            quando = datetime.datetime.fromisoformat(str(q.get("timestamp")).replace("Z", "+00:00")).timestamp()
        except ValueError:
            raise assinatura.Falsa("sem hora") from None
        if abs(time.time() - quando) > FOLGA:
            raise assinatura.Falsa("pedido velho")
        with self.trava:
            i = q.get("requestId")
            if not i or i in self.vistos:
                raise assinatura.Falsa("pedido repetido")
            self.vistos[i] = 1
            while len(self.vistos) > 2000:
                self.vistos.popitem(last=False)


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads, de = True, frozenset()

    def verify_request(self, _pedido, quem):
        """Outro aparelho da rede nem chega a mandar nada."""
        return quem[0] in self.de or quem[0] == "127.0.0.1"


def servidor(skill, confere, guarda, porta=PORTA, de=frozenset()):
    vagas = threading.BoundedSemaphore(JUNTOS)

    class Porta(http.server.BaseHTTPRequestHandler):
        protocol_version, timeout, server_version, sys_version = "HTTP/1.1", 10, "caixinha", ""

        def _diz(self, n, d=None):
            b = json.dumps(d, ensure_ascii=False).encode() if d is not None else b""
            self.send_response(n); self.send_header("Content-Type", "application/json;charset=UTF-8"); self.send_header("Content-Length", str(len(b)))
            if n != 200:
                self.send_header("Connection", "close"); self.close_connection = True
            self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            self._diz(404)

        def do_POST(self):
            ini = time.monotonic()
            n = self.headers.get("Content-Length") or ""
            if self.path != "/alexa":
                return self._diz(404)
            if not n.isdigit() or not 0 < int(n) <= MAIOR:
                return self._diz(400)
            if not vagas.acquire(blocking=False):
                return self._diz(503)
            try:
                corpo = self.rfile.read(int(n))
                confere(corpo, self.headers.get("SignatureCertChainUrl"), self.headers.get("Signature-256"))
                e = json.loads(corpo)
                guarda(e)
                r = skill.atende(e, ini)
                print("pedido", (e["request"].get("intent") or {}).get("name") or e["request"].get("type"), round((time.monotonic() - ini) * 1000), "ms", flush=True)
                self._diz(200, r)
            except assinatura.Falsa as x:
                print("recusado:", x, flush=True); self._diz(400)
            except (ValueError, AttributeError, TypeError, KeyError) as x:
                print("torto:", type(x).__name__, flush=True); self._diz(400)
            except OSError as x:
                print("rede", type(x).__name__, flush=True); self.close_connection = True
            except Exception as x:
                print("erro", type(x).__name__, flush=True); self._diz(500)
            finally:
                vagas.release()

        def log_message(self, *a):
            pass
    s = Servidor(("0.0.0.0" if de else "127.0.0.1", porta), Porta); s.de = de
    return s


def main():
    os.umask(0o077)
    os.makedirs(DADOS, exist_ok=True)
    s = servidor(Skill(Quiron(AGE), Comodos(os.path.join(DADOS, "comodos.json")), instante), assinatura.Confere(), Guarda(SKILL), de=DE)
    print("porta da Alexa pronta" + ("" if SKILL else ", mas falta ALEXA_SKILL_ID: recusa tudo") + ("" if AGE else ". So ensaio"), flush=True)
    s.serve_forever()


if __name__ == "__main__":
    main()
