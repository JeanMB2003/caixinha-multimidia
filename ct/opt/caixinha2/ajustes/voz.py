"""Quíron: palavra, sensibilidade, som (no programa de voz), voz da resposta e a entrada do microfone."""
import array
import os
import subprocess
import sys
import time

from PySide6.QtCore import Property, QTimer, Signal, Slot

from ajustes.fundo import Fundo
from partes.arquivos import grava, le

E = {"agc": "number.caixinha_voz_mic_auto_gain", "ruido": "select.caixinha_voz_mic_noise_suppression",
     "palavra1": "select.caixinha_voz_wake_word", "palavra2": "select.caixinha_voz_wake_word_2",
     "sens1": "number.caixinha_voz_wake_word_1_sensitivity", "fim": "select.caixinha_voz_deteccao_de_fim_de_fala",
     "pensa": "switch.caixinha_voz_thinking_sound"}
APLICA = "/usr/local/bin/caixinha-mic-aplica"


class Voz(Fundo):
    mudou = Signal()          # aqui, e nao no Fundo (ver la)

    def __init__(self, cx, wd):
        super().__init__(cx)
        self.casa, self._nivel, self._medindo, self._teste = wd.casa, -1, False, ""
        self._vozes = {"lista": [], "atual": ""}
        self._falando, self._fim = "", QTimer(self, singleShot=True)
        self._fim.timeout.connect(self._calou)
        wd.vozMudou.connect(self.mudou)

    ha = property(lambda s: s.casa.voz)

    def _um(self, k):
        s = self.ha.estados.get(E[k])
        if not s or s["state"] in ("unavailable", "unknown"):
            return None
        a = s["attributes"]
        return {"v": s["state"], "ops": a.get("options") or [], "min": a.get("min", 0), "max": a.get("max", 1), "passo": a.get("step", 1)}

    @Slot(str, "QVariant")
    def poe(self, k, v):
        if k not in E:
            return
        dom = E[k].split(".")[0]
        svc, d = {"select": ("select/select_option", {"option": str(v)}), "number": ("number/set_value", {"value": v}),
                  "switch": ("switch/turn_" + ("on" if v else "off"), {})}[dom]
        self.ha.otimista(E[k], state=("on" if v else "off") if dom == "switch" else str(v))
        self.ha.servico(svc, {"entity_id": E[k], **d})
        self.mudou.emit()

    @Slot(str, "QVariant")
    def poeMic(self, k, v):
        """fonte (traseiro, frontal) ou boost (0 a 3)."""
        if k == "fonte" and v in ("traseiro", "frontal") or k == "boost" and int(v) in range(4):
            grava("voz.json", {**le("voz.json", {}), k: v if k == "fonte" else int(v)})
            self.mudou.emit()
            self.fora(lambda: subprocess.run([APLICA], timeout=5, check=True), None, "Não consegui mudar o microfone")

    # -- voz da resposta: as do servidor de IA; a escolhida fica em voz.json e o Quiron a le a cada fala
    @staticmethod
    def _fala_ia():
        p = os.environ.get("QUIRON_CODIGO", "/opt/quiron")
        if p not in sys.path:
            sys.path.append(p)
        import wyoming
        return wyoming

    def _acha_vozes(self):
        w = self._fala_ia()
        l = w.vozes()
        e = w.voz_escolhida()
        return e if e in l else next((v for v in l if "kronos" in v), l[0] if l else ""), l

    def _poe_vozes(self, r):
        atual, l = r
        def nome(v):
            q = v.split("-")
            return "Quíron" if "kronos" in v else (q[1] if len(q) > 1 else v).replace("_", " ").capitalize()
        l = sorted(l, key=lambda v: ("kronos" not in v, v))
        self._vozes = {"lista": [{"id": v, "nome": nome(v), "casa": "kronos" in v} for v in l], "atual": atual}

    @Slot()
    def leVozes(self):
        self.fora(self._acha_vozes, self._poe_vozes)

    @Slot(str)
    def escolheVoz(self, v):
        """Escolhe (se for outra) e fala uma frase curta com ela."""
        self._falando = v
        self._fim.start(15000)
        self.mudou.emit()
        if v != self._vozes["atual"]:
            if not any(x["id"] == v for x in self._vozes["lista"]):
                return self._calou()
            grava("voz.json", {**le("voz.json", {}), "voz_resposta": v})
            self._vozes = {**self._vozes, "atual": v}
        self._fala()

    def _fala(self):
        v = self._falando

        def f():
            rate, pcm, _ = self._fala_ia()._fala("Oi, eu sou o Quíron. A luz da garagem está acesa.", 12, v)
            if self._falando == v:      # tocou em outra enquanto esta era feita
                subprocess.run(["paplay", "--client-name=teste-voz", "--raw", "--format=s16le", f"--rate={rate}", "--channels=1"], input=pcm, timeout=15)
        self.fora(f, lambda _r: self._falando == v and self._calou(), "O servidor de voz não respondeu")

    def _calou(self):
        self._falando = ""
        self.mudou.emit()

    # -- medidor: 6 segundos ouvindo, nada e guardado
    @Slot()
    def mede(self):
        if self._medindo:
            return
        self._medindo = True

        def f():
            p = subprocess.Popen(["parec", "-d", "caixinha_mic", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=60"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                t = time.time()
                while time.time() - t < 6 and (b := p.stdout.read(3200)):
                    n = max(abs(x) for x in array.array("h", b)) / 32768
                    self._na_tela.emit(lambda n=n: setattr(self, "_nivel", n))
            finally:
                p.kill(); p.wait()
        self.fora(f, lambda _r: self._parou(), "O microfone não respondeu")

    # -- grava 5 segundos e toca de volta, do jeito que o Quiron recebe
    @Slot()
    def testa(self):
        if self._medindo:
            return
        from ajustes import pessoas
        self._medindo, self._teste = True, "Fale agora… gravando 5 segundos"
        self.mudou.emit()

        def diz(t):
            self._na_tela.emit(lambda: setattr(self, "_teste", t))

        def f():
            arq = "/run/voz/teste.wav"
            try:
                b = pessoas.ouve(5, lambda: False, lambda n: self._na_tela.emit(lambda: setattr(self, "_nivel", n)))
                if len(b) < 16000:
                    raise pessoas.Falha("Não consegui gravar")
                diz("Tocando de volta…")
                with open(arq, "wb") as w:
                    w.write(pessoas.wav(b, pessoas.ganho()))
                subprocess.run(["paplay", "--client-name=teste-microfone", "--volume=65536", arq], timeout=15)
            finally:
                if os.path.exists(arq):
                    os.unlink(arq)
                self._na_tela.emit(self._parou)
        self.fora(f, None, "O microfone não respondeu")

    def _parou(self):
        self._nivel, self._medindo, self._teste = -1, False, ""

    v = Property("QVariantMap", lambda s: {k: x for k in E if (x := s._um(k))}, notify=mudou)
    mic = Property("QVariantMap", lambda s: {"fonte": "traseiro", "boost": 1, **le("voz.json", {})}, notify=mudou)
    vozes = Property("QVariantMap", lambda s: s._vozes, notify=mudou)
    falando = Property(str, lambda s: s._falando, notify=mudou)
    teste = Property(str, lambda s: s._teste, notify=mudou)
    nivel = Property(float, lambda s: s._nivel, notify=mudou)
