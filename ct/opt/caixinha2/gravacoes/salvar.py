"""Guardar na caixinha: foto de agora ou de um horario, e trecho de video. Sempre grava num nome provisorio e so no fim troca."""
import os
import shutil
import time
import urllib.request

from nucleo import frigate


def pasta(nome):
    p = os.path.expanduser("~/" + nome)
    os.makedirs(p, exist_ok=True)
    return p


def _baixa(caminho, destino, prazo):
    tmp = destino + ".parte"
    try:
        with urllib.request.urlopen(frigate.url(caminho), timeout=prazo) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        if os.path.getsize(tmp) < 1000:
            raise ValueError("vazio")
        os.replace(tmp, destino)
        return True
    except Exception as e:
        print("gravacoes:", type(e).__name__, flush=True)
        return False
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _nome(cam, t):
    return f"{cam}-{time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(t or time.time()))}"


def foto(cam, t=0):
    if t:
        return _baixa(f"/api/{cam}/recordings/{t:.1f}/snapshot.png", f"{pasta('Imagens')}/{_nome(cam, t)}.png", 20)
    return _baixa(f"/api/{cam}/latest.jpg?quality=95", f"{pasta('Imagens')}/{_nome(cam, 0)}.jpg", 10)


def trecho(cam, de, ate):
    return _baixa(f"/api/{cam}/start/{de:.0f}/end/{ate:.0f}/clip.mp4", f"{pasta('Vídeos')}/{_nome(cam, de)}.mp4", 180)
