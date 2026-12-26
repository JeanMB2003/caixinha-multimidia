#!/usr/bin/env python3
"""Caixinha 2.0 (prototipo): a interface e o proprio compositor Wayland, em Qt Quick. Sem sway.
As conexoes vem de /opt/multimidia/nucleo, as mesmas da interface GTK."""
import ctypes
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
_FP = os.path.expanduser("~/.local/share/flatpak/exports/share")
os.environ["XDG_DATA_DIRS"] = f"{_FP}:{os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share'}"
if os.path.exists("/usr/local/bin/bwrap-lxc"):
    os.environ["FLATPAK_BWRAP"] = "/usr/local/bin/bwrap-lxc"
sys.path.insert(0, "/opt/multimidia")
from gi.repository import GLib  # noqa: E402
from PySide6.QtCore import Property, QCoreApplication, QObject, Qt, QTimer, Signal, Slot  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from shiboken6 import Shiboken  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from nucleo import frigate, ponte  # noqa: E402
from nucleo.tocadores import Mpris  # noqa: E402
from acoes.fora import Porta  # noqa: E402
from acoes.lista import Acoes, liga, passo  # noqa: E402
from acoes.midia import Midia  # noqa: E402
from acoes.telinha import Juntas  # noqa: E402
from bandeja.central import Bandeja  # noqa: E402
from avisos.apps import Apps as AvisosApps  # noqa: E402
from avisos.cameras import Cameras as AvisosCameras  # noqa: E402
from avisos.central import Avisos  # noqa: E402
from ajustes.noturno import Noturno  # noqa: E402
from acoes import arquivos as acoes_arquivos, aparencia, cameras as acoes_cameras, efeitos, links as acoes_links  # noqa: E402
from ajustes.monitores import Monitores  # noqa: E402
from ajustes.prefs import Prefs  # noqa: E402
from acoes.pareia import Pareia  # noqa: E402
from ajustes import energia  # noqa: E402
from ajustes.conexoes import Conexoes  # noqa: E402
from ajustes.ssh import Ssh  # noqa: E402
from ajustes.web import Web  # noqa: E402
from ajustes.sistema import Sistema  # noqa: E402
from ajustes.voz import Voz  # noqa: E402
from ajustes.pessoas import Pessoas  # noqa: E402
from ajustes.programa import Programa  # noqa: E402
from ajustes.rede import Rede  # noqa: E402
from ajustes.taxa import Taxa  # noqa: E402
from gravacoes.central import Gravacoes  # noqa: E402
from musica.busca import Musica  # noqa: E402
from musica.modo import Modo  # noqa: E402
from chromium.baixas import Baixas  # noqa: E402
from chromium.ponte import Navegador  # noqa: E402
from pesquisa.central import Pesquisa  # noqa: E402
from arquivos import disco  # noqa: E402
from arquivos.central import Arquivos  # noqa: E402
from arquivos.ftp import Ftp  # noqa: E402
from arquivos.guardados import Guardados  # noqa: E402
from fotos.central import Fotos  # noqa: E402
from musica.acervo import Acervo  # noqa: E402
from videos.central import Videos  # noqa: E402
from links.central import Links  # noqa: E402
from devquiron.central import DevQuiron  # noqa: E402
from devtuya.central import DevTuya  # noqa: E402
from som.deapp import SomDoApp  # noqa: E402
from som.saidas import Som  # noqa: E402
from relogio.tempo import Tempo  # noqa: E402
from papel.estilo import Estilo  # noqa: E402
from partes import apps, giro as _giro, mudou, prateleira, segunda, vivo, voz  # noqa: E402
from partes.encerra import encerra  # noqa: E402
from partes.arquivos import RUN, VAR, le  # noqa: E402
from partes.faixas import Faixas  # noqa: E402
from partes.controle import Controle  # noqa: E402
from partes.servidor import Servidor  # noqa: E402
from partes.trackpad import Trackpad  # noqa: E402
from relogio.descanso import Descanso  # noqa: E402
from widgets.central import Widgets  # noqa: E402

TELA = ctypes.CDLL(f"{AQUI}/libtela.so")
TELA.cx_tecla.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_char_p]
TELA.cx_pc.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
TELA.cx_tom.argtypes = [ctypes.c_double] * 3
TELA.cx_modo.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
TECLAS = {" ": (65, 0)}  # letra -> (codigo no teclado ABNT2, shift)
for _ini, _n, _s in ((10, "1234567890-=", "!@#$%\0&*()_+"), (24, "qwertyuiop", "QWERTYUIOP"), (38, "asdfghjklç", "ASDFGHJKLÇ"),
                     (49, "'", '"'), (52, "zxcvbnm,.;", "ZXCVBNM<>:"), (97, "/", "?"), (35, "[", "{"), (51, "]", "}")):
    for _i in range(len(_n)):
        TECLAS[_n[_i]] = (_ini + _i, 0)
        TECLAS[_s[_i]] = (_ini + _i, 1)


class Caixinha(QObject):
    mudou = Signal()
    barraMudou = Signal()
    gavetaMudou = Signal()
    musicaMudou = Signal()
    vozMudou = Signal()
    volumeMudou = Signal()
    camerasMudou = Signal()
    servidorMudou = Signal()
    relogioMudou = Signal()
    giroMudou = Signal()
    aviso = Signal(str)
    pedeAbrir = Signal(str)
    comando = Signal(str, str)
    resposta = Signal(str)
    _na_tela = Signal(object)

    def __init__(self):
        super().__init__()
        self._na_tela.connect(lambda f: f(), Qt.QueuedConnection)
        self.nome_caixinha, self.papel = "Caixinha 2.0", None
        self._cores, self._musica, self._voz, self._vol, self._cams = {}, {}, {"estado": "parado"}, 50, []
        self._serv, self._servidor, self._lendo = {}, Servidor(), False
        self._rel = {"card": True, "auto": False, **le("relogio.json", {})}
        self._tema_t = 0
        self._tema()
        self.acoes = Acoes(self)
        self._lado, self.prefs = "pe", Prefs(self)
        self._gira()
        self.prefs.mudou.connect(self._gira)
        self.papel = Estilo(self)
        self.avisos = Avisos(self, self.prefs)
        self._apps = apps.lista()
        self._vigia = apps.Vigia(self._apps_mudaram)
        self.mpris = Mpris(lambda: GLib.idle_add(self._tocador))
        frigate.Cameras.ouvir(self._cameras)
        frigate.Cameras.carrega()
        ponte.ponte_inicia(self)
        self._t = [self._relogio(1000, self._posicao), self._relogio(120, self._le_voz), self._relogio(4000, self._le_vol),
                   self._relogio(5000, self._tema)]
        self._le_vol()

    def _relogio(self, ms, f):
        t = QTimer(self); t.timeout.connect(f); t.start(ms)
        return t

    # -- para a ponte da extensao (roda na linha do GLib, que aqui e a mesma da tela)
    def abre_link(self, u):
        nav = getattr(self, "nav", None)
        if not (nav and nav.manda("abre", u=u)):      # aberto: aba nova na janela dele. Fechado: abre com o endereco
            apps.lanca(apps.COMANDOS["chromium"] + [u])
        self.pedeAbrir.emit("chromium")

    def _aviso(self, texto, *_a):
        self.aviso.emit(texto)

    # -- tema
    def _tema(self):
        try:
            t = os.path.getmtime(f"{VAR}/tema.json")
        except OSError:
            t = 1
        t = (t, time.localtime().tm_hour)   # o modo noturno pode mudar com a hora
        if t == self._tema_t:
            return
        self._tema_t = t
        r = subprocess.run([sys.executable, f"{AQUI}/cores.py"], capture_output=True, text=True,
                           env={k: v for k, v in os.environ.items() if not k.startswith("QT_")})
        try:
            self._cores = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            print("tema:", r.stderr[-300:], flush=True)
        self.mudou.emit()

    # -- apps
    @Slot(str, result=bool)
    def lanca(self, ident):
        """True: vai chegar uma janela. False: ainda nao existe na 2.0."""
        c = apps.comando(ident)
        if not c:
            return False
        try:
            apps.lanca(c)
        except OSError as e:
            print("abrir", ident, e, flush=True)
            return False
        return True

    def _gira(self):
        n = self.prefs.p.get("tela_lado", "pe")
        if n != self._lado and n in _giro.LADOS:
            self._lado = n
            self.giroMudou.emit()

    @Slot(str)
    def responde(self, r):
        self.resposta.emit(r)

    @Slot(str, result=str)
    def appDaJanela(self, app_id):
        return apps.da_janela(app_id)

    @Slot(str, result=bool)
    def temJanela(self, ident):
        """App de verdade (abre uma janela), e nao uma tela da propria caixinha."""
        return ident == "busca" or bool(apps.comando(ident))      # busca: a janela de resultados do Chromium

    def _apps_mudaram(self):
        self._apps = apps.lista()
        self.mudou.emit()
        self.barraMudou.emit()
        self.gavetaMudou.emit()

    # -- barra e gaveta
    @Slot("QVariantList")
    def poeFixados(self, lista):
        prateleira.poe_fixados([str(i) for i in lista], self._ids())
        self.barraMudou.emit()

    @Slot(str, "QVariantList")
    def poeFixadosDe(self, chave, lista):
        prateleira.poe_fixados_de(chave, [str(i) for i in lista], self._ids())
        self.barraMudou.emit()

    @Slot(str)
    def poeGaveta(self, d):
        prateleira.poe_gaveta(json.loads(d))

    def _ids(self):
        return [a["id"] for a in self._apps]

    @Slot(int)
    def mata(self, pid):
        """Fechar a forca: so o app que nao obedeceu ao pedido de fechar."""
        encerra(pid)

    # -- teclado da tela -> app em foco
    @Slot(str)
    def digita(self, letra):
        if letra in TECLAS:
            scan, sh = TECLAS[letra]
            TELA.cx_tecla(scan, sh, ord(letra.upper()), letra.encode())

    @Slot(int)
    def especial(self, tecla):
        scan = {int(Qt.Key_Backspace): 22, int(Qt.Key_Return): 36}.get(tecla)
        if scan:
            TELA.cx_tecla(scan, 0, tecla, b"")

    # -- musica
    def _tocador(self):
        p = self.mpris.players.get(self.mpris.atual() or "", {})
        pos = self._musica.get("pos", 0) if p.get("titulo") == self._musica.get("titulo") else 0
        self._musica = {"nome": p.get("nome", ""), "titulo": p.get("titulo", ""), "artista": p.get("artista", ""), "capa": p.get("capa", ""),
                        "tocando": p.get("estado") == "Playing", "dur": float(p.get("duracao") or 0), "pos": pos}
        self.musicaMudou.emit()
        return False

    def _posicao(self):
        def cb(pos, dur, _b):
            if self._musica and (pos, dur) != (self._musica.get("pos"), self._musica.get("dur")):
                self._musica = {**self._musica, "pos": float(pos), "dur": float(dur or 0)}
                self.musicaMudou.emit()
        if self._musica.get("tocando"):
            self.mpris.posicao(cb)

    @Slot(str)
    def musica(self, metodo):
        self.mpris.chama(metodo)

    @Slot(result=str)
    def pastaFotos(self):
        return disco.pasta("imagens")

    @Slot(float)
    def vaiPara(self, seg):
        self.mpris.busca_tempo(seg)

    # -- volume
    def _le_vol(self):
        def f():
            r = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], capture_output=True, text=True)
            m = re.search(r"(\d+)%", r.stdout)
            if m:
                v = int(m.group(1))
                self._na_tela.emit(lambda: self._poe_vol(v))
        threading.Thread(target=f, daemon=True).start()

    def _poe_vol(self, v):
        if v != self._vol:
            self._vol = v
            self.volumeMudou.emit()

    @Slot(int)
    def mudaVolume(self, v):
        v = max(0, min(self.prefs.teto_volume(), v))
        self._poe_vol(v)
        subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{v}%"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # -- cameras
    def _cameras(self):
        self._cams = [{"id": n, "nome": frigate.Cameras.nome(n), "url": frigate.url(f"/api/{n}/latest.jpg"),
                       "rtsp": (frigate.Cameras.stream(n) or "").replace("rtspt://", "rtsp://", 1)} for n in frigate.Cameras.nomes]
        self.camerasMudou.emit()

    # -- servidor (so le enquanto o card dele esta na tela)
    @Slot()
    def leServidor(self):
        if self._lendo:
            return
        self._lendo = True

        def f():
            d = self._servidor.le()
            self._na_tela.emit(lambda: self._poe_serv(d))
        threading.Thread(target=f, daemon=True).start()

    def _poe_serv(self, d):
        self._serv, self._lendo = d, False
        self.servidorMudou.emit()

    # -- card do Relogio na metade da tela (mesmo arquivo da interface antiga)
    @Slot(str, bool)
    def poeRelogio(self, chave, valor):
        self._rel = {**self._rel, chave: valor}
        try:
            with open(f"{VAR}/relogio.json", "w") as f:
                json.dump(self._rel, f)
        except OSError as e:
            print("relogio:", e, flush=True)
        self.relogioMudou.emit()

    # -- Quíron (estado escrito por /opt/voz/ponte.py)
    def _le_voz(self):
        n = voz.estado()
        if n is None:
            return
        if n != self._voz:
            self._voz = n
            self.vozMudou.emit()
        ms = 40 if n["estado"] == "respondendo" else 120      # falando: a palavra acende na hora dela
        if self._t[1].interval() != ms:
            self._t[1].setInterval(ms)

    @Slot()
    def calaKronos(self):
        def f():
            voz.cala()
        threading.Thread(target=f, daemon=True).start()

    cores = Property("QVariantMap", lambda s: s._cores, notify=mudou)
    apps = Property("QVariantList", lambda s: s._apps, notify=mudou)
    inicio = Property("QVariantList", lambda s: [i for i in le("inicio.json", []) if not i.startswith(("ha:", "link:"))], notify=mudou)
    fixadosPor = Property("QVariantMap", lambda s: prateleira.fixados_por(), notify=barraMudou)
    fixados = Property("QVariantList", lambda s: prateleira.fixados(), notify=barraMudou)
    gaveta = Property(str, lambda s: json.dumps(prateleira.gaveta([i for i in s._ids() if i != "lixeira"])      # ela vem do Arquivos, nao da gaveta
                      ), notify=gavetaMudou)
    faixa = Property("QVariantMap", lambda s: s._musica, notify=musicaMudou)
    voz = Property("QVariantMap", lambda s: s._voz, notify=vozMudou)
    volume = Property(int, lambda s: s._vol, notify=volumeMudou)
    cameras = Property("QVariantList", lambda s: s._cams, notify=camerasMudou)
    camerasInicio = Property("QVariantList", lambda s: [c for c in s._cams if c["id"] in le("cameras.json", {}).get("inicio", [])], notify=camerasMudou)
    servidor = Property("QVariantMap", lambda s: s._serv, notify=servidorMudou)
    servidorNoInicio = Property(bool, lambda s: bool(le("sistema.json", {}).get("inicio", True)), notify=servidorMudou)
    relogio = Property("QVariantMap", lambda s: s._rel, notify=relogioMudou)
    logoAoLigar = Property(bool, lambda s: os.environ.get("CX_LOGO") != "0", constant=True)
    giro = Property(int, lambda s: _giro.de(s._lado), notify=giroMudou)
    soquete = Property(str, lambda s: apps.SOQUETE, constant=True)


def liga_tudo(cx, wd, ds):
    """Junta as acoes de cada parte e abre as portas de fora."""
    def brilho(v):
        n = passo(v, max(0, wd._brilho))
        if n is None or wd._brilho < 0:
            return "sem controle de brilho"
        wd.poeBrilho(n)
        cx.acoes.barra.emit("brilho")
    cx.acoes.junta(efeitos.mapa(cx.prefs))
    cx.acoes.junta(aparencia.mapa(cx.prefs, cx.papel))
    cx.acoes.junta(acoes_cameras.mapa(cx, cx.grav, cx.prefs))
    cx.acoes.junta(acoes_links.mapa(cx, wd, cx.lk))
    cx.acoes.junta({"downloads": cx.dl.pede})
    cx.acoes.junta(acoes_arquivos.mapa(cx, cx.arq, cx.vid, cx.ms))
    cx.acoes.junta({"nome_aparelho": wd.nomeDeFora, "brilho": brilho, "bluetooth": lambda v: wd.ligaBt(liga(v, wd.bt.get("ligado"))),
                    "wifi": lambda v: wd.wifiFaz("ligar" if liga(v, wd.wifi.get("ligado")) else "desligar", {}),
                    "nao_perturbe": lambda v: cx.prefs.poe(dnd_agora=liga(v, cx.prefs.p["dnd_agora"])),
                    "noturno": lambda v: cx.papel.poe("modo", "noturno" if liga(v, cx._cores.get("noturno")) else "colorido"),
                    "papel": cx.papel.poePapel, "saida": cx.som.troca, "musica": cx.mus.pede, **{n: lambda v: cx.som.poeKronos(liga(v, cx.som._mudo() == "off")) for n in ("quiron_ouvir", "kronos_ouvir")},
                    "reinicia_interface": lambda v: energia.interface(cx), "reinicia_caixinha": lambda v: energia.caixinha(cx, "reboot"), "desliga_caixinha": lambda v: energia.caixinha(cx, "shutdown"),
                    "acende": lambda v: wd.casa.liga(v, True), "apaga": lambda v: wd.casa.liga(v, False)})
    wd.leBrilho()
    cx.guarda = [Porta(cx, cx.acoes, cx.prefs, cx.papel), Noturno(cx, cx.prefs, wd, ds, TELA.cx_tom), AvisosCameras(cx, cx.avisos, cx.prefs), AvisosApps(cx, cx.avisos, cx.prefs)]
    cx.acoes.junta({"testa_aviso": lambda v: cx.guarda[2].testa(v or ""), "avisos_diz": lambda v: " ".join(cx.avisos.diz().split())})


def main():
    mudou.leva()      # antes de qualquer um ler os atalhos
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGTERM, lambda *_a: QCoreApplication.quit())
    QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app = QGuiApplication(sys.argv)
    cx = Caixinha()
    TELA.cx_registra()
    m = QQmlApplicationEngine()
    m.rootContext().setContextProperty("cx", cx)
    wd = Widgets(cx)
    m.rootContext().setContextProperty("wd", wd)
    TELA.cx_parado.restype = ctypes.c_longlong
    ds = Descanso(cx, lambda: TELA.cx_parado() / 1000)
    m.rootContext().setContextProperty("descansa", ds)
    rc = m.rootContext().setContextProperty
    cx.som, cx.mus, cx.red, cx.grav, cx.lk = Som(cx, wd), Musica(cx), Rede(cx), Gravacoes(cx), Links(cx)
    rc("gr", cx.grav); rc("lk", cx.lk)
    cx.midia = Midia(cx)
    cx.paginas = {"hv": Voz(cx, wd), "pes": Pessoas(cx, wd), "con": Conexoes(cx), "sis": Sistema(cx), "web": Web(cx), "ssh": Ssh(cx), "pgm": Programa(cx), "par": Pareia(cx, cx.midia), "dt": DevTuya(cx), "dq": DevQuiron(cx)}
    for n, o in cx.paginas.items():
        rc(n, o)
    rc("som", cx.som); rc("mus", cx.mus); rc("red", cx.red)
    cx.taxa = Taxa(cx); rc("taxa", cx.taxa)
    cx.sap = SomDoApp(cx); rc("sap", cx.sap)
    rc("acoes", cx.acoes); rc("aj", cx.prefs); rc("est", cx.papel); rc("av", cx.avisos)
    cx.bandeja = Bandeja(cx); rc("bj", cx.bandeja)
    cx.faixas = Faixas(cx); rc("faixas", cx.faixas)
    cx.tempo = Tempo(cx, wd, ds); rc("tp", cx.tempo)
    cx.arq = Arquivos(cx); cx.vid = Videos(cx); cx.ms = Acervo(cx, cx.arq)
    cx.gd, cx.fp = Guardados(cx, cx.arq), Ftp(cx, cx.arq)
    cx.nav = Navegador(cx); cx.nav.ouve("falha", lambda m: apps.lanca(apps.COMANDOS["chromium"] + [m["u"]]) if m.get("f") == "abre" and str(m.get("u", "")).startswith("http") else None); cx.dl = Baixas(cx, cx.nav, cx.gd, cx.arq); rc("dl", cx.dl)
    cx.pq = Pesquisa(cx, cx.nav); rc("pq", cx.pq)
    cx.ft = Fotos(cx, cx.arq, cx.gd); rc("ft", cx.ft)
    rc("gd", cx.gd); rc("fp", cx.fp)
    rc("arq", cx.arq); rc("vid", cx.vid); rc("ms", cx.ms)
    cx.mm = Modo(cx); rc("mm", cx.mm)
    cx.juntas = Juntas(cx, ds, cx.mm)
    liga_tudo(cx, wd, ds)
    cx.mon = Monitores(cx, app); rc("mon", cx.mon)
    cx.tkp = Trackpad(cx, app); rc("tkp", cx.tkp)
    m.load(f"{AQUI}/qml/Main.qml")
    if not m.rootObjects():
        sys.exit("a interface nao carregou")
    ptr = Shiboken.getCppPointer(m.rootObjects()[0])[0]
    def tamanho():
        w, h = _giro.tamanho(cx.giro, cx.prefs.p["tela_escala"])
        if not TELA.cx_modo(ptr, w * 2, h * 2, 60000):
            print("tela: os apps nao vao saber o tamanho dela", flush=True)
        _giro.guarda(f"{RUN}/tela2.json", w, h, cx.giro)
    tamanho()
    cx.giroMudou.connect(tamanho)
    escala = [cx.prefs.p["tela_escala"]]

    def mudou_escala():
        if cx.prefs.p["tela_escala"] != escala[0]:
            escala[0] = cx.prefs.p["tela_escala"]
            tamanho()
    cx.prefs.mudou.connect(mudou_escala)
    TELA.cx_toque()
    if not TELA.cx_pc(ptr, RUN.encode()):
        print("pc: sem teclado, mouse e tela ao vivo", flush=True)
    cx.segunda = segunda.abre(m, app, AQUI)      # depois do cx_pc, que pega a primeira janela

    def poe_segunda():
        if cx.segunda:
            cx.segunda.confere()
        else:
            cx.segunda = segunda.abre(m, app, AQUI)

    def tira_segunda(nome=None):
        if cx.segunda:
            cx.segunda.fecha(nome)
    cx.vivo = vivo.Vivo(app, f"{AQUI}/libmonitor.so", poe_segunda, tira_segunda)
    signal.signal(signal.SIGTERM, lambda *_a: (cx.vivo._solta(), QCoreApplication.quit()))      # mandaram parar: nao foi queda
    ctl = Controle(cx)
    pulso = QTimer(); pulso.timeout.connect(lambda: None); pulso.start(500)  # deixa o Python atender os sinais
    r = app.exec()
    cx.vivo.fim()
    tira_segunda()
    cx.grav.som.poe("")
    cx.mm.escuta(False)
    del ctl, m
    sys.exit(r)


if __name__ == "__main__":
    main()
