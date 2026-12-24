"""Musica que chega do PC com o YT Music fechado: abre o app, espera carregar e so entao toca."""
import threading
import time

from . import ytmusic

PRAZO = 60          # segundos ate desistir
FOLGA = 3           # a API responde antes de o player aceitar musica
_trava = threading.Lock()
_pedidos = []       # o que falta tocar: funcoes, na ordem
_abrindo = False


def fechado(e):
    """O erro e de app fechado (ninguem na porta), e nao de musica que falhou?"""
    return isinstance(getattr(e, "reason", e), ConnectionRefusedError)


def _pronto():
    try:
        return bool(ytmusic._fila()) or bool((ytmusic.ytm("GET", "/api/v1/song") or {}).get("videoId"))
    except (OSError, ValueError):
        return None


def _espera():
    """True quando da para tocar. App sem nada na fila tambem serve, depois de um tempo."""
    fim, vivo = time.time() + PRAZO, 0
    while time.time() < fim:
        p = _pronto()
        if p is not None:
            vivo = vivo or time.time()
            if p or time.time() - vivo > 8:
                time.sleep(FOLGA)
                return True
        time.sleep(1)
    return False


def _roda(avisa):
    global _abrindo
    ok = _espera()
    while True:
        with _trava:
            if not ok or not _pedidos:
                _pedidos.clear()
                _abrindo = False
                break
            f = _pedidos.pop(0)
        try:
            f()
        except Exception as e:
            print("ytm_abre:", type(e).__name__, flush=True)
            avisa("O YT Music abriu, mas não tocou a música")
    if not ok:
        avisa("O YT Music não abriu")


def depois(toca, abre, avisa, troca=False):
    """Guarda o pedido e abre o app (uma vez so). troca: vale no lugar dos que ainda esperavam."""
    global _abrindo
    with _trava:
        if troca:
            _pedidos.clear()
        _pedidos.append(toca)
        if _abrindo:
            return
        _abrindo = True
    abre()
    threading.Thread(target=_roda, args=(avisa,), daemon=True).start()


def abrindo():
    return _abrindo


_acordando = threading.Lock()


class NaoAbriu(Exception):
    pass


def acorda(abre, calado=False):
    """Para quem pode esperar (fora da linha da tela): se o app estiver fechado, abre e so volta quando ele puder tocar.
    calado: foi so uma busca, entao nao deixa a ultima musica voltar a tocar sozinha."""
    with _acordando:        # o segundo pedido espera o primeiro abrir
        try:
            ytmusic.ytm("GET", "/api/v1/song")
            return
        except Exception as e:
            if not fechado(e):
                raise
        abre()
        if not _espera():
            raise NaoAbriu("o YT Music nao abriu")
        if calado:
            cala()


def acordando():
    return _acordando.locked()


def cala(prazo=4):
    fim = time.time() + prazo
    while time.time() < fim:
        if (ytmusic.ytm("GET", "/api/v1/song") or {}).get("isPaused") is False:
            ytmusic.ytm("POST", "/api/v1/pause")
            return
        time.sleep(.3)
