"""Prova que as conexoes funcionam sem nenhuma tela. Rodar DENTRO da caixinha, como o usuario som:
  python3 nucleo_sem_tela.py /opt/multimidia
Nao toca, nao pausa e nao move nada: so le (a ponte sobe numa porta de teste)."""
import json
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/opt/multimidia")
from gi.repository import GLib  # noqa: E402
from nucleo import frigate, ponte, tocadores, ytmusic  # noqa: E402

ruim = 0


def ve(nome, ok, extra=""):
    global ruim
    ruim += not ok
    print("ok   " if ok else "FALHA", nome, extra, flush=True)


def gira(seg, ate=lambda: False):
    fim = time.time() + seg
    while time.time() < fim and not ate():
        GLib.MainContext.default().iteration(False)
        time.sleep(0.02)


def pede(caminho, dados=None):
    r = urllib.request.Request(f"http://127.0.0.1:{ponte.PONTE_PORTA}{caminho}",
                               data=json.dumps(dados).encode() if dados is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=5) as x:
            return x.status, x.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


class Tela:  # o minimo que uma interface precisa oferecer
    nome_caixinha, papel, links = "Teste", None, []

    def abre_link(self, u):
        self.links.append(u)

    def _aviso(self, *_a):
        pass


ve("nada de Gtk carregado", "gi.repository.Gtk" not in sys.modules)
ponte.PONTE_PORTA = 18097
tela = Tela()
ponte.ponte_inicia(tela)
ve("extensao: status", pede("/status")[0] == 200)
ve("extensao: chave errada e recusada", pede("/oi", {"chave": "x"})[0] == 403)
ve("extensao: chave certa entra", pede("/oi", {"chave": ponte.ponte_chave()})[0] == 200)
pede("/link", {"chave": ponte.ponte_chave(), "url": "https://example.com/"})
gira(2, lambda: tela.links)
ve("extensao: link chega na interface", tela.links == ["https://example.com/"])

fotos = []
frigate.Cameras.aquece = lambda n: fotos.append(list(n))
frigate.Cameras.carrega()
gira(25, lambda: frigate.Cameras.pronto)
ve("cameras: lista do Frigate", frigate.Cameras.pronto and bool(frigate.Cameras.nomes), f"{len(frigate.Cameras.nomes)} camera(s)")
ve("cameras: pede as fotos a interface", bool(fotos))
ve("cameras: endereco do video", all(frigate.Cameras.stream(c) for c in frigate.Cameras.nomes))

tocadores.Mpris._comando = lambda *_a: None  # so leitura: o teste nao pode pausar nada
m = tocadores.Mpris(lambda: None)
gira(1)
ve("musica: leitura dos tocadores", isinstance(m.players, dict), f"{len(m.players)} tocador(es)")
ve("musica: MPD responde", m._mpd("status") is not None)
if "--ytm" in sys.argv:
    try:
        ytmusic.ytm("GET", "/api/v1/song")
        ve("YT Music responde", True)
    except Exception as e:
        ve("YT Music responde", False, type(e).__name__)
print("falhas:", ruim)
sys.exit(bool(ruim))
