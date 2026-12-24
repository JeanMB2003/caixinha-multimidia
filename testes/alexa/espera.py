"""Insistir, esperar e continuar, com um Quiron de mentira e os prazos de verdade: python3 testes/alexa/espera.py (Linux, uns 20 s)."""
import json
import os
import socketserver
import sys
import tempfile
import threading
import time

D = tempfile.mkdtemp(prefix="alexa-prova-"); os.environ["QUIRON_SOQUETE"] = D + "/q.sock"
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../ct/opt/alexa"))
from quiron import PROIBIDAS, Comodos, Quiron  # noqa: E402
from skill import Skill, aviso_de  # noqa: E402

DEMORA, visto, erros = {"seis e meio": 6.5, "sete e meio": 7.5}, [], 0


class Falso(socketserver.StreamRequestHandler):
    def handle(self):
        m = json.loads(self.rfile.readline())
        if m["texto"] not in PROIBIDAS:
            visto.append(m)
        time.sleep(next((s for k, s in DEMORA.items() if k in m["texto"]), 0))
        p = {"marca": m["marca"], "origem": m["origem"], "fase": "pronto", "via": "regra", "feito": [{"nome": "luz"}] if "acende" in m["texto"] else [], "pergunta": False, "resposta": "resposta de " + m["texto"]}
        self.wfile.write((json.dumps({"estado": {"pedidos": [p]}}) + "\n").encode())


class Servidor(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True


def ve(o, certo, x=""):
    global erros
    erros += not certo; print("ok  " if certo else "ERRO", o, x if not certo else "")


threading.Thread(target=Servidor(D + "/q.sock", Falso).serve_forever, daemon=True).start()


def conversa(sid, *falas):
    """-> [(texto, fica aberta, segundos, avisos)]"""
    av, at, r = [], None, []
    sk = Skill(Quiron(True), Comodos(D + "/c.json"), lambda e: av.append(aviso_de(e["request"])))
    for i, v in falas:
        av.clear(); ini = time.monotonic()
        x = sk.atende({"session": {"new": at is None, "sessionId": sid, "attributes": at or {}}, "request": {"type": "IntentRequest", "intent": {"name": i, "slots": {"pedido": {"value": v}}}}})
        at = x["sessionAttributes"]; r.append((x["response"]["outputSpeech"]["text"], not x["response"]["shouldEndSession"], time.monotonic() - ini, list(av)))
    return r


saida = {}
ts = [threading.Thread(target=lambda n=n, f=f: saida.update({n: conversa(n, *f)})) for n, f in {
    "insiste": [("Quem", "é lincoln atriz de grey's anatomy quantos anos ela tem"), ("Livre", "pesquise"), ("Livre", "pode pesquisar")],
    "outra": [("Livre", "pesquise")], "luz": [("Acende", "a luz da sala")],
    "cabe": [("Livre", "pesquisa seis e meio")], "passa": [("Livre", "conta sete e meio"), ("Livre", "sim")]}.items()]
[t.start() for t in ts]; [t.join() for t in ts]
de = {t: [m["conversa"] for m in visto if m["texto"] == t] for t in {m["texto"] for m in visto}}
dela = de["quem é lincoln atriz de grey's anatomy quantos anos ela tem?"][0]
ve("pesquise vai na mesma conversa", dela in de["pesquise"], de); ve("pode pesquisar tambem", de["pode pesquisar"] == [dela], de)
ve("outra sessao e outra conversa", len(set(de["pesquise"])) == 2, de)
ve("fica aberta depois de responder", all(x[1] for x in saida["insiste"]), saida["insiste"]); ve("luz numa frase so fecha", not saida["luz"][0][1])
t, fica, s, av = saida["cabe"][0]; print(f"     busca de 6,5 s: {s:.1f} s, aviso {av}")
ve("6,5 s cabe, com aviso", t == "resposta de pesquisa seis e meio" and fica and s < 7 and av == ["Estou pesquisando, só um instante."], saida["cabe"])
(t, fica, s, av), (t2, f2, s2, _) = saida["passa"]; print(f"     resposta de 7,5 s: {s:.1f} s -> {t}; depois do sim, {s2:.1f} s -> {t2}")
ve("7,5 s: responde antes de a Alexa desistir", s < 7.1 and fica and "Quer que eu conte" in t and av == ["Só um instante."], saida["passa"])
ve("o sim traz a mesma resposta, sem pedir de novo", t2 == "resposta de conta sete e meio" and f2 and "sim" not in de and len(de["conta sete e meio"]) == 1, saida["passa"])
print("erros:", erros); sys.exit(bool(erros))
