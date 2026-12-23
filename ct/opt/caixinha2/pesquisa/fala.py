"""Escreve o que a pessoa falar: o microfone abre so ao tocar nele, fecha quando ela para, e o servidor de voz da casa devolve o texto.
Nada e guardado."""
import array
import json
import math
import re
import socket
import subprocess
import time

FORMATO = {"rate": 16000, "width": 2, "channels": 1}
PEDACO = 3200            # 0,1 s


def servidor():
    try:
        with open("/etc/multimidia/conexoes.env", encoding="utf8") as f:
            m = re.search(r"^IA_LOCAL=(?:\w+://)?([^/:\s]+)", f.read(), re.M)
        return (m.group(1), 10700) if m else None
    except OSError:
        return None


def ouve(segue, nivel, prazo=8):
    """O som da frase, ou b"" se ninguem falou. segue(): False para parar ja. nivel(0..1): para a animacao."""
    p = subprocess.Popen(["parec", "-d", "caixinha_mic", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=60"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    som, piso, falou, calado, ini = [], [], 0, 0, time.monotonic()
    try:
        while segue() and time.monotonic() - ini < prazo:
            b = p.stdout.read(PEDACO)
            if len(b) < PEDACO:
                break
            a = array.array("h", b)
            v = math.sqrt(sum(x * x for x in a[::4]) / (len(a) / 4))
            som.append(b)
            nivel(min(1.0, v / 5000))
            if len(piso) < 3:
                piso.append(v)
                continue
            alto = v > max(260, 2.4 * min(piso))
            falou += alto
            calado = 0 if alto else calado + 1
            if falou >= 2 and calado >= 11 or not falou and len(som) > 45:
                break
    finally:
        p.kill()
        p.wait()
    return b"".join(som) if falou >= 2 else b""


def escreve(som, onde=None):
    onde = onde or servidor()
    if not onde:
        raise OSError("sem servidor")
    with socket.create_connection(onde, 3) as s:
        s.settimeout(15)

        def manda(tipo, d, p=b""):
            s.sendall(json.dumps({"type": tipo, "data": d, "payload_length": len(p)}).encode() + b"\n" + p)
        manda("transcribe", {"language": "pt", "name": "direto"})
        manda("audio-start", FORMATO)
        for i in range(0, len(som), 32000):
            manda("audio-chunk", FORMATO, som[i:i + 32000])
        manda("audio-stop", {})
        f = s.makefile("rb")
        while True:
            c = f.readline()
            if not c:
                raise OSError("fechou")
            m = json.loads(c)
            d = m.get("data") or {}
            if n := m.get("data_length"):
                d = {**d, **json.loads(f.read(n))}
            if n := m.get("payload_length"):
                f.read(n)
            if m["type"] == "transcript":
                return (d.get("text") or "").strip().rstrip(".!")
