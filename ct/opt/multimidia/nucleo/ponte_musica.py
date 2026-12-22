"""O que a extensao do navegador ve e controla no YT Music da caixinha: estado, botoes, busca e fila."""
import re

from gi.repository import GLib

from . import ytm_abre, ytm_vel
from .ytmusic import ytm, ytm_itens, ytm_tocar

VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")


class Recusa(Exception):
    """Mensagem pronta para a extensao mostrar."""


def _pede(metodo, caminho, dados=None):
    try:
        return ytm(metodo, caminho, dados)
    except Exception as e:
        print("ponte:", type(e).__name__, flush=True)
        raise Recusa("O YT Music da caixinha está fechado") from None


def abre_e(central, toca, troca=False):
    """YT Music fechado (ou ainda abrindo): abre e deixa a musica para quando carregar. False: ja esta aberto."""
    if not hasattr(central, "acoes"):   # interface antiga: continua so avisando
        return False
    if not ytm_abre.abrindo():
        try:
            ytm("GET", "/api/v1/song")
            return False
        except Exception as e:
            if not ytm_abre.fechado(e):
                raise
    na_tela = lambda f: GLib.idle_add(lambda: (f(), False)[1])
    ytm_abre.depois(toca, lambda: na_tela(lambda: (central._aviso("Do PC: abrindo o YT Music…"), central.acoes.faz("abrir_minimizado", "ytmusic"))),
                    lambda x: na_tela(lambda: central._aviso(x)), troca)
    return True


def _som(central):
    """Volume e saida so existem na interface 2.0; sem eles a extensao esconde a barra."""
    s = getattr(central, "som", None)
    return {"volume": getattr(central, "_vol", None) if hasattr(central, "acoes") else None, "saida": getattr(s, "atual", "") if s else ""}


def estado(central):
    s = {}
    try:
        s = ytm("GET", "/api/v1/song") or {}
    except Exception:   # app fechado: nada tocando
        pass
    v = str(s.get("videoId") or "")
    return {"ok": True, "video": v if VIDEO.fullmatch(v) else "", "titulo": str(s.get("title") or "")[:120], "artista": str(s.get("artist") or "")[:120],
            "capa": f"https://i.ytimg.com/vi/{v}/mqdefault.jpg" if VIDEO.fullmatch(v) else "", "tocando": bool(s) and not s.get("isPaused"),
            "pos": float(s.get("elapsedSeconds") or 0), "dur": float(s.get("songDuration") or 0), **_som(central)}


def acompanha(d):
    """Musica que chegou do PC toca na velocidade de la. Extensao antiga nao manda, e ai nada muda."""
    if d.get("vel"):
        try:
            ytm_vel.poe(d["vel"])
        except Exception as e:      # a musica ja esta tocando: so a velocidade ficou como estava
            print("ponte: velocidade", type(e).__name__, flush=True)


def controla(central, d):
    acao = d.get("acao")
    rota = {"play": "toggle-play", "toca": "play", "pausa": "pause", "next": "next", "previous": "previous"}.get(acao)
    if rota:
        _pede("POST", "/api/v1/" + rota)
    elif acao == "ir":
        _pede("POST", "/api/v1/seek-to", {"seconds": max(0, int(float(d.get("valor") or 0)))})
    elif acao == "velocidade":
        try:
            return {"ok": True, "vel": ytm_vel.poe(d.get("valor") or 1)}
        except ytm_vel.SemPorta as e:
            raise Recusa(str(e)) from None
        except OSError:
            raise Recusa("O YT Music da caixinha não respondeu") from None
    elif acao == "volume" and hasattr(central, "acoes"):
        n = str(max(0, min(100, int(float(d.get("valor") or 0)))))
        GLib.idle_add(lambda: (central.acoes.faz("volume", n), False)[1])
    else:
        raise Recusa("Esse botão não existe nesta versão da caixinha")
    return {"ok": True}


def busca(d):
    q = " ".join(str(d.get("q") or "").split())[:120]
    return {"ok": True, "itens": [{"id": i["id"], "t": i["t"], "a": i["a"]} for i in ytm_itens(_pede("POST", "/api/v1/search", {"query": q}), 12)] if q else []}


def fila(central, d):
    v = str(d.get("video") or "")
    if not VIDEO.fullmatch(v):
        raise Recusa("Esse vídeo não serve")
    try:
        if abre_e(central, lambda: ytm_tocar(v, False)):
            return {"ok": True, "abrindo": True}
        ytm_tocar(v, False)
    except Exception:
        raise Recusa("O YT Music da caixinha está fechado") from None
    GLib.idle_add(central._aviso, f"Na fila: {d.get('titulo') or 'do PC'}"[:80], 3, "cast")
    return {"ok": True}
