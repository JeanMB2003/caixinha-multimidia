"""Pessoas da voz: quem o Quíron conhece, e o cadastro de uma pessoa nova (30 frases lidas no microfone da caixinha).
As gravacoes ficam so no ia-local. Durante o cadastro o Quíron fica mudo, para nao responder as frases."""
import array
import io
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import wave

from PySide6.QtCore import Property, QTimer, Signal, Slot

import conexoes_dados as cd
from ajustes.frases import FRASES
from ajustes.fundo import Fundo
from partes.arquivos import grava as guarda, le

CHAVE = "/etc/multimidia/filtro-voz.chave"
SERVICO = "/etc/systemd/system/voz-assistente.service"
MUDO, VOLUME = "switch.caixinha_voz_mute", "number.caixinha_voz_mic_volume"
MOTIVO = {"baixo": "Ficou baixo demais. Chegue um pouco mais perto e repita", "estourou": "O som estourou. Afaste um pouco e repita",
          "curto": "Gravou pouco. Repita a frase", "poucas": "Faltam frases para cadastrar", "negado": "O IA Local recusou a caixinha"}
PARADO = 300         # segundos sem ninguem mexer: desiste e devolve o microfone


class Falha(Exception):
    """Mensagem pronta para mostrar na tela."""


def pede(rota, corpo=None, **q):
    base = cd.ia_endereco("IA_CADASTRO").rstrip("/")
    if not base:
        raise Falha("Falta o endereço do IA Local em Conexões")
    if corpo is not None and not isinstance(corpo, bytes):
        corpo = json.dumps(corpo).encode()
    try:
        r = urllib.request.Request(base + rota + ("?" + urllib.parse.urlencode(q) if q else ""), data=corpo, headers={"X-Chave": open(CHAVE).read().strip()})
        with urllib.request.urlopen(r, timeout=40) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e).get("erro", "")
        except ValueError:
            m = ""
        raise Falha(MOTIVO.get(m, "O IA Local não aceitou")) from None
    except (OSError, ValueError):
        raise Falha("O IA Local não respondeu") from None


def ouve(seg, para, nivel):
    """PCM do microfone: ate seg segundos, ou ate para() ser verdade."""
    p = subprocess.Popen(["parec", "-d", "caixinha_mic", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=60"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    b, t = b"", time.time()
    try:
        while len(b) < seg * 32000 and time.time() - t < seg + 4 and not para():
            x = p.stdout.read(3200)
            if not x:
                break
            b += x
            nivel(max(map(abs, array.array("h", x[:len(x) // 2 * 2]))) / 32768)
    finally:
        p.kill()
        p.wait()
    return b[:len(b) // 2 * 2]


def wav(pcm, g):
    """O filtro tem que conhecer a voz como ela chega nele: com o ganho do assistente."""
    s = io.BytesIO()
    with wave.open(s, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(array.array("h", (max(-32768, min(32767, int(v * g))) for v in array.array("h", pcm))).tobytes())
    return s.getvalue()


def ganho():
    try:
        return 10 ** (float(re.search(r"VOZ_GANHO_DB=([0-9.]+)", open(SERVICO).read()).group(1)) / 20)
    except (OSError, AttributeError, ValueError):
        return 1.0


class Pessoas(Fundo):
    mudou = Signal()          # aqui, e nao no Fundo (ver la)
    acabou = Signal()         # cadastro pronto: a pagina volta para a lista

    def __init__(self, cx, wd):
        super().__init__(cx)
        self.casa, self._e, self._cad, self._nivel, self._ganho = wd.casa, {}, None, 0.0, ganho()
        self._t = QTimer(self, interval=15000, timeout=self._vigia)
        self._t.start()

    ha = property(lambda s: s.casa.voz)      # onde moram o mudo e o volume

    # -- quem esta cadastrado
    def _veio(self, d):
        self._e = {"ok": True, "separar": bool(d.get("separar")), "bloquear": bool(d.get("bloquear")),
                   "pessoas": [{"id": p["id"], "nome": p["nome"], "falta": bool(p.get("provisorio"))} for p in d.get("pessoas") or []]}

    def _faz(self, f):
        def g():
            try:
                f()
                return pede("/estado")
            except Falha as e:
                return e

        def pronto(r):
            if isinstance(r, Falha):
                self._e = {**self._e, "ok": False, "erro": str(r)}
            else:
                self._veio(r)
        self.fora(g, pronto)

    @Slot()
    def le(self):
        self._faz(lambda: None)

    @Slot(str, bool)
    def poe(self, k, v):
        if k in ("separar", "bloquear"):
            self._faz(lambda: pede("/opcoes", {k: v}))

    @Slot(str)
    def tira(self, i):
        self._faz(lambda: pede("/descadastrar", b"", nome=i))

    # -- cadastro
    @Slot(str)
    def comeca(self, nome):
        nome = nome.strip()[:30]
        if self._cad or not re.search(r"\w", nome):
            return
        self._cad = c = {"nome": nome, "n": 0, "fase": "abrindo", "dica": "Preparando…", "pcm": None, "para": False, "em": time.time()}
        self.mudou.emit()

        def f():
            try:
                pede("/comeca", b"", nome=nome)
            except Falha as e:
                return e

        def pronto(r):
            if self._cad is not c:
                if not r:
                    self.fora(lambda: pede("/cancela", b"", nome=nome))
                return
            if r:
                self._cad = None
                self.cx.aviso.emit(str(r))
                self.acabou.emit()
                return
            self._cala(True)
            self._frase(0)
        self.fora(f, pronto)

    def _frase(self, n, dica=""):
        self._cad.update(n=n, pcm=None, fase="pronto", em=time.time(),
                         dica=dica or "Toque no microfone e leia a frase" + (", agora de mais longe" if n % 3 == 2 else ""))
        self.mudou.emit()

    @Slot()
    def repete(self):
        if self._cad and self._cad["fase"] == "gravado":
            self._frase(self._cad["n"])

    @Slot()
    def grava(self):
        """Comeca a gravar a frase; se ja esta gravando, termina."""
        c = self._cad
        if not c or c["fase"] not in ("pronto", "gravado", "gravando"):
            return
        c["em"] = time.time()
        if c["fase"] == "gravando":
            c["para"] = True
            return
        c.update(fase="gravando", para=False, pcm=None, dica="Gravando… toque de novo quando terminar")
        self.mudou.emit()

        def f():
            try:
                return ouve(6, lambda: c["para"], lambda n: self._na_tela.emit(lambda: setattr(self, "_nivel", n)))
            except OSError:
                return b""

        def pronto(b):
            self._nivel = 0.0
            if self._cad is not c:
                return
            if len(b) < 32000:
                c.update(fase="pronto", dica="Gravou pouco. Toque no microfone e repita")
            else:
                c.update(fase="gravado", pcm=b, dica="Gravado! Siga para a próxima, ou repita")
        self.fora(f, pronto)

    @Slot()
    def proxima(self):
        c = self._cad
        if not c or c["fase"] != "gravado":
            return
        n, pcm, ultima = c["n"], c["pcm"], c["n"] == len(FRASES) - 1
        try:
            v = float(self.ha.estados.get(VOLUME, {}).get("state", 100)) / 100
        except ValueError:
            v = 1
        g = self._ganho * max(.1, v)
        c.update(fase="mandando", em=time.time(), dica="Cadastrando…" if ultima else "Guardando…")
        self.mudou.emit()

        def f():
            try:
                pede("/gravar", wav(pcm, g), nome=c["nome"], n=n)
                if ultima:
                    pede("/cadastrar", b"", nome=c["nome"])
            except Falha as e:
                return e

        def pronto(r):
            if self._cad is not c:
                return
            if r:
                self._frase(n, str(r))
            elif not ultima:
                self._frase(n + 1)
            else:
                self._cad = None
                self._cala(False)
                self.cx.aviso.emit(f"O assistente já conhece {c['nome']}")
                self.le()
                self.acabou.emit()
        self.fora(f, pronto)

    @Slot()
    def desiste(self):
        """Saiu da pagina no meio: apaga o que gravou e devolve o microfone."""
        c, self._cad = self._cad, None
        if not c:
            return
        c["para"] = True
        self._cala(False)
        self.fora(lambda: pede("/cancela", b"", nome=c["nome"]))
        self.mudou.emit()

    # -- o microfone nunca pode ficar mudo por causa de um cadastro que nao terminou
    def _cala(self, sim):
        d = le("voz.json", {})
        if sim:
            if (self.ha.estados.get(MUDO) or {}).get("state") != "off":
                return        # ja estava mudo: fica como a pessoa deixou
        elif not d.get("mudo_cadastro"):
            return
        guarda("voz.json", {**d, "mudo_cadastro": sim})
        self.ha.servico("switch/turn_" + ("on" if sim else "off"), {"entity_id": MUDO})

    def _vigia(self):
        if self._cad:
            if time.time() - self._cad["em"] > PARADO:
                self.desiste()
                self.acabou.emit()
        elif (self.ha.estados.get(MUDO) or {}).get("state") == "on":      # sobrou de uma queda no meio
            self._cala(False)

    def _c(self):
        c = self._cad
        return {} if not c else {"nome": c["nome"], "n": c["n"], "total": len(FRASES), "frase": FRASES[c["n"]], "fase": c["fase"], "dica": c["dica"]}

    estado = Property("QVariantMap", lambda s: s._e, notify=mudou)
    cad = Property("QVariantMap", _c, notify=mudou)
    nivel = Property(float, lambda s: s._nivel, notify=mudou)
    total = Property(int, lambda s: len(FRASES), constant=True)
