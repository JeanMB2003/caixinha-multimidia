"""Velocidade do YT Music (0,25x a 2x). A API dele nao tem isso: vai pela porta de controle do proprio app, que so atende dentro da caixinha."""
import json
import urllib.request

PORTA = 26539       # partes/apps.py abre o YT Music com ela
_JS = "(r=>{const p=document.querySelector('#movie_player'),v=document.querySelector('video');if(p&&p.setPlaybackRate)p.setPlaybackRate(r);if(v)v.playbackRate=r;return v?v.playbackRate:0})(%s)"


class SemPorta(Exception):
    """YT Music fechado, ou aberto antes de existir esta porta."""


def _pagina(porta, onde):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/json", timeout=3) as r:
            return next((x["webSocketDebuggerUrl"] for x in json.load(r) if x.get("type") == "page" and onde in x.get("url", "")), None)
    except (OSError, ValueError):
        return None


def poe(vel, porta=PORTA, onde="music.youtube.com"):
    """Muda agora e devolve a velocidade que ficou."""
    import websocket
    v = max(.25, min(2.0, round(float(vel), 2)))
    u = _pagina(porta, onde)
    if not u:
        raise SemPorta("Feche e abra o YT Music da caixinha para mudar a velocidade")
    w = websocket.create_connection(u, timeout=4, suppress_origin=True)
    try:
        w.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": _JS % v, "returnByValue": True}}))
        while True:
            r = json.loads(w.recv())
            if r.get("id") == 1:
                return float(((r.get("result") or {}).get("result") or {}).get("value") or 0)
    finally:
        w.close()
