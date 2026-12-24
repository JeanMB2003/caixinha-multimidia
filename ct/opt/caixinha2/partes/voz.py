"""Quíron: o que ele esta fazendo (estado escrito por /opt/voz/ponte.py) e mandar parar."""
import json
import time


def estado():
    try:
        d = json.load(open("/run/voz/estado.json"))
    except (OSError, ValueError):
        return None
    if time.time() - d.get("em", 0) > 200:
        d["estado"] = "parado"
    n = {"estado": d.get("estado", "parado"), "fala": d.get("fala") or "", "resposta": d.get("resposta") or "", "em": d.get("em", 0), "i": -1,
         "etapa": d.get("etapa") or "", "aviso": d.get("aviso") or {}, "cartao": d.get("cartao") or {}, "nome": d.get("nome") or "Quíron"}
    t = d.get("tempos") or []
    if n["estado"] == "respondendo" and t:
        try:
            p = json.load(open("/run/voz/posicao.json"))
            if "/tts_proxy/" in p.get("url", "") and p["url"] != (d.get("antiga") or ""):
                agora = p["pos"] + min(1.0, time.monotonic() - p["em"]) + .05
                n["i"] = sum(x <= agora for x in t) - 1
        except (OSError, ValueError, KeyError):
            pass
    return n


def cala():
    try:
        import websocket
        c = websocket.create_connection("ws://127.0.0.1:6055/", timeout=3)
        c.send(json.dumps({"command": "stop_pipeline"})); time.sleep(.2); c.close()
    except Exception as e:
        print("kronos: parar:", e, flush=True)
