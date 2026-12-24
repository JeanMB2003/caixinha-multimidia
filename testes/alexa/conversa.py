"""Conversa com a IA de verdade e a casa de mentira: QUIRON_OLLAMA=<endereco:porta> QUIRON_RAIZ=... python3 testes/alexa/conversa.py. Mostra o que a Alexa diria e o tempo."""
import json
import os
import subprocess
import sys
import tempfile
import time

A = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(A, "../.."); Q = os.path.abspath(os.environ.get("QUIRON_RAIZ") or R)
D = tempfile.mkdtemp(prefix="alexa-prova-"); os.environ["QUIRON_SOQUETE"] = D + "/q.sock"
sys.dont_write_bytecode = True; sys.path.insert(0, R + "/ct/opt/alexa")
from quiron import Comodos, Quiron  # noqa: E402
from skill import Skill  # noqa: E402

CONVERSAS = [[("Livre", "quem é Meredith Grey"), ("Livre", "e quem fez o papel"), ("Livre", "em que cidade a série se passa")], [("Conta", "uma piada engraçada"), ("Livre", "conta outra")],
             [("Livre", "ligue a lâmpada da sala"), ("Livre", "agora desliga ela")], [("Livre", "tá muito escuro aqui na sala")], [("Quando", "foi a independência do Brasil")],
             [("Livre", "abre o portão"), ("Livre", "então me mostra as câmeras")]]
if sys.argv[1:]:      # frases dadas na linha: uma conversa so
    CONVERSAS = [[("Livre", f) for f in sys.argv[1:]]]
casa = subprocess.Popen([sys.executable, "-B", A + "/casa.py", D, Q], stdout=subprocess.DEVNULL, env={**os.environ, "ALEXA_IA": "1", "QUIRON_HUB": "127.0.0.1:9", "PYTHONPATH": Q + "/ct/opt/multimidia"})
try:
    for _ in range(100):
        if os.path.exists(D + "/q.sock"):
            break
        time.sleep(.1)
    sk = Skill(Quiron(True), Comodos(D + "/comodos.json"))
    for n, c in enumerate(CONVERSAS):
        at = None
        for i, v in c:
            ini = time.monotonic()
            r = sk.atende({"session": {"new": at is None, "sessionId": f"s{n}", "attributes": at or {}}, "context": {"System": {"device": {"deviceId": "eco"}}},
                           "request": {"type": "IntentRequest", "intent": {"name": i, "slots": {"pedido": {"value": v}}}}})
            at = r["sessionAttributes"]
            print(f"{n + 1} {time.monotonic() - ini:4.1f} s  {i}: {v}\n         -> {r['response']['outputSpeech']['text']}{'' if not r['response']['shouldEndSession'] else '   [fecha]'}")
    if os.path.exists(D + "/ordens"):
        with open(D + "/ordens", encoding="utf8") as f:
            print("ordens:", *[l.strip() for l in f])
finally:
    casa.kill()
