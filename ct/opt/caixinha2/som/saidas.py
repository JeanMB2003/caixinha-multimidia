"""Por onde o som sai (servico caixinha-bt), nivel do microfone e o "Quíron ouvindo" (programa de voz)."""
import json
import re
import subprocess
import threading
import urllib.request

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

from acoes.midia import API, manda


MUDO = "switch.caixinha_voz_mute"


def _limpa(n):
    return re.sub(r"[^a-z0-9]", "", n.lower())


MIC = "caixinha_mic"      # pelo nome: a entrada padrao do sistema e o proprio som da caixa (monitor), e o controle mexia nela

class Som(QObject):
    mudou = Signal()
    _na_tela = Signal(object)

    def __init__(self, cx, wd):
        super().__init__(cx)
        self.cx, self.wd, self._s, self._mic, self._lendo = cx, wd, [], -1, False
        self._na_tela.connect(lambda f: f() and self.mudou.emit(), Qt.QueuedConnection)
        wd.vozMudou.connect(self.mudou)

    @Slot()
    def le(self):
        if self._lendo:
            return
        self._lendo = True

        def f():
            s, m = self._s, self._mic
            try:
                with urllib.request.urlopen(API + "/estado", timeout=4) as r:
                    d = json.load(r)
                con = d.get("conectado") or {}
                s = [{"id": x["id"], "nome": x["nome"], "sub": "HDMI" if "hdmi" in x["id"].lower() else "Bluetooth" if "bluez" in x["id"] else "Com fio",
                      "icone": "bluetooth" if "bluez" in x["id"] else "tv" if "hdmi" in x["id"].lower() else "speaker", "on": x["id"] == d.get("saida_atual"), "mac": ""} for x in d.get("saidas", [])]
                s += [{"id": p["mac"], "nome": p.get("nome") or "Aparelho", "sub": "Bluetooth · conecta ao escolher", "icone": "bluetooth", "on": False, "mac": p["mac"]}
                      for p in d.get("pareados", []) if p["mac"] != con.get("mac")]
            except (OSError, ValueError, KeyError) as e:
                print("som:", type(e).__name__, flush=True)
            r = subprocess.run(["pactl", "get-source-volume", MIC], capture_output=True, text=True)
            if x := re.search(r"(\d+)%", r.stdout):
                m = int(x.group(1))
            self._na_tela.emit(lambda: self._chegou(s, m))
        threading.Thread(target=f, daemon=True).start()

    def _chegou(self, s, m):
        """Igual ao que ja estava: nao avisa (avisar redesenha a lista e pisca)."""
        novo = (s, m) != (self._s, self._mic)
        self._s, self._mic, self._lendo = s, m, False
        return novo

    @Slot(str)
    def usa(self, i):
        x = next((s for s in self._s if s["id"] == i), None)
        if x:
            manda("conectar" if x["mac"] else "saida", i)
            if not x["mac"]:
                self._s = [{**s, "on": s["id"] == i} for s in self._s]
                self.mudou.emit()

    def troca(self, v):
        """Acao "saida": pelo nome, ou a proxima da lista."""
        s = [x for x in self._s if not x["mac"]]
        a = _limpa(v)
        alvo = next((x for x in self._s if a and a in _limpa(x["nome"] + x["sub"])), None)
        if not a and s:
            alvo = s[(next((i for i, x in enumerate(s) if x["on"]), -1) + 1) % len(s)]
        if not alvo:
            return "nao achei essa saida"
        self.usa(alvo["id"])
        self.cx.aviso.emit("Som em " + alvo["nome"])

    @Slot(int)
    def poeMic(self, v):
        self._mic = max(0, min(100, v))
        subprocess.Popen(["pactl", "set-source-volume", MIC, f"{self._mic}%"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.mudou.emit()

    def _mudo(self):
        return (self.wd.casa.voz.estados.get(MUDO) or {}).get("state")

    @Slot(bool)
    def poeKronos(self, v):
        if self._mudo() is None:
            return self.cx.aviso.emit("O assistente não respondeu")
        self.wd.casa.voz.otimista(MUDO, state="off" if v else "on")
        self.wd.casa.voz.servico("switch/turn_" + ("off" if v else "on"), {"entity_id": MUDO})
        self.mudou.emit()

    saidas = Property("QVariantList", lambda s: s._s, notify=mudou)
    atual = Property(str, lambda s: next((x["nome"] for x in s._s if x["on"]), ""), notify=mudou)
    mic = Property(int, lambda s: s._mic, notify=mudou)
    temKronos = Property(bool, lambda s: s._mudo() in ("on", "off"), notify=mudou)
    kronos = Property(bool, lambda s: s._mudo() == "off", notify=mudou)
