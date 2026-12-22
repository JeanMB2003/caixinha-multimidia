"""Quíron: palavra, sensibilidade, som, modelo da IA (tudo mora no Home Assistant) e a entrada do microfone."""
import array
import os
import subprocess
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
        self.ha, self._modelo, self._nivel, self._medindo, self._teste = wd.casa.ha, {}, -1, False, ""
        self._vozes = {"lista": [], "atual": "", "motor": ""}
        self._falando, self._fim = "", QTimer(self, singleShot=True)
        self._fim.timeout.connect(self._calou)
        wd.casaMudou.connect(self.mudou)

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

    # -- modelo da IA
    @Slot()
    def leModelo(self):
        import ia_modelo
        self.fora(ia_modelo.estado, lambda r: setattr(self, "_modelo", r))

    @Slot(str)
    def poeModelo(self, m):
        import ia_modelo
        self.cx.aviso.emit("Trocando o modelo…")
        self.fora(lambda: ia_modelo.troca(m), lambda r: (setattr(self, "_modelo", r), self.cx.aviso.emit("Modelo trocado")), "Não deu para trocar o modelo")

    # -- voz da resposta (mora no assistente do Home Assistant)
    @staticmethod
    def _acha_vozes():
        from ia_modelo import _pergunta
        r = _pergunta({"type": "assist_pipeline/pipeline/list"})[0]
        ps = r.get("pipelines") or []
        p = next((x for x in ps if x["id"] == r.get("preferred_pipeline")), ps[0] if ps else None)
        if not p or not p.get("tts_engine"):
            return p, []
        v = _pergunta({"type": "tts/engine/voices", "engine_id": p["tts_engine"], "language": p.get("tts_language") or "pt_BR"})[0]
        return p, [x["voice_id"] for x in v.get("voices") or []]

    def _poe_vozes(self, r):
        p, l = r
        def nome(v):
            q = v.split("-")
            return "Quíron" if "kronos" in v else (q[1] if len(q) > 1 else v).replace("_", " ").capitalize()
        l = sorted(l, key=lambda v: ("kronos" not in v, v))
        self._vozes = {"lista": [{"id": v, "nome": nome(v), "casa": "kronos" in v} for v in l],
                       "atual": (p or {}).get("tts_voice") or "", "motor": (p or {}).get("tts_engine") or ""}

    @Slot()
    def leVozes(self):
        self.fora(self._acha_vozes, self._poe_vozes)

    @Slot(str)
    def escolheVoz(self, v):
        """Escolhe (se for outra) e fala uma frase curta com ela."""
        self._falando = v
        self._fim.start(15000)
        self.mudou.emit()
        if v == self._vozes["atual"]:
            return self._fala()
        self._poe_voz(v, lambda r: (self._poe_vozes(r), self._fala() if self._vozes["atual"] == v else self._calou()))

    def _fala(self):
        self.ouveVoz()
        self._fim.start(5000)

    def _calou(self):
        self._falando = ""
        self.mudou.emit()

    def _poe_voz(self, v, pronto):
        def f():
            from ia_modelo import _pergunta
            p, l = self._acha_vozes()
            if v in l:
                _pergunta({"type": "assist_pipeline/pipeline/update", "pipeline_id": p["id"], **{k: x for k, x in p.items() if k != "id"}, "tts_voice": v})
            return self._acha_vozes()
        self.fora(f, pronto, "O Home Assistant não aceitou a troca")

    @Slot()
    def ouveVoz(self):
        if not self._vozes["atual"]:
            return self.cx.aviso.emit("Sem resposta do Home Assistant")
        self.ha.servico("tts/speak", {"entity_id": self._vozes["motor"], "media_player_entity_id": "media_player.caixinha_voz_media_player",
                                      "message": "Oi, eu sou o Quíron. A luz da garagem está acesa.", "language": "pt_BR", "options": {"voice": self._vozes["atual"]}})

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

    # -- grava 5 segundos e toca de volta, do jeito que o Home Assistant recebe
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
    modelo = Property("QVariantMap", lambda s: s._modelo, notify=mudou)
    vozes = Property("QVariantMap", lambda s: s._vozes, notify=mudou)
    falando = Property(str, lambda s: s._falando, notify=mudou)
    teste = Property(str, lambda s: s._teste, notify=mudou)
    nivel = Property(float, lambda s: s._nivel, notify=mudou)
