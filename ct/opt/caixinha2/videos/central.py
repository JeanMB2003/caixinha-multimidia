"""O objeto "vid" da tela: qual video, os outros da mesma pasta, a legenda do lado e o ponto em que a pessoa parou."""
import html
import os
import re

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from arquivos import disco
from partes.arquivos import grava, le

TEMPO = re.compile(r"(?:(\d+):)?(\d+):(\d+)[.,](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[.,](\d+)")


def legenda(p):
    """Lê .srt ou .vtt: [[inicio_ms, fim_ms, texto], ...]"""
    with open(p, "rb") as f:
        b = f.read(4 << 20)
    try:
        t = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = b.decode("cp1252", "replace")
    r = []
    for bloco in re.split(r"\n\s*\n", t.replace("\r\n", "\n").replace("\r", "\n")):
        l = bloco.strip().split("\n")
        k = next((i for i, x in enumerate(l) if "-->" in x), None)
        m = TEMPO.search(l[k]) if k is not None else None
        if not m:
            continue
        g = [int(x or 0) for x in m.groups()]
        ms = lambda a: (a[0] * 3600 + a[1] * 60 + a[2]) * 1000 + int(str(a[3])[:3])
        x = html.unescape(re.sub(r"<[^>]+>|\{\\[^}]*\}", "", "\n".join(l[k + 1:]))).strip()
        if x:
            r.append([ms(g[:4]), ms(g[4:]), x])
    return sorted(r)


class Videos(QObject):
    mudou = Signal()
    parada = Signal()       # mudou o ponto em que algum parou
    pede = Signal(str)      # tocar | pausar | alterna | +10 | -10 (acoes de fora)

    def __init__(self, cx):
        super().__init__(cx)
        self._p, self._lista, self._leg, self._onde = "", [], [], le("videos.json", {})

    @Slot(str)
    def abre(self, p):
        mesmo = p == self._p
        self._p = p
        self._onde["ultimo"] = p
        pasta = os.path.dirname(p)
        try:
            self._lista = sorted((f for f in disco.lista(pasta) if f["t"] == "vid"), key=disco.ORDENS["nome"])
        except OSError:
            self._lista = []
        self._leg = []
        base = os.path.splitext(os.path.basename(p))[0]
        try:
            for n in sorted(os.listdir(pasta), key=lambda n: ("pt" not in n.lower(), n)):
                if n.lower().endswith((".srt", ".vtt")) and n.startswith(base):
                    self._leg = legenda(os.path.join(pasta, n))
                    break
        except OSError:
            pass
        self.mudou.emit()
        if mesmo:      # o endereco nao mudou, entao o player aberto nao percebe
            self.pede.emit("tocar")

    @Slot(int, int)
    def parou(self, pos, dur):
        """Guarda onde parou; no comeco e no fim nao vale a pena."""
        if not self._p:
            return
        self._onde.pop(self._p, None)
        partes = self._onde.setdefault("partes", {})
        partes.pop(self._p, None)
        if pos > 15000 and dur and pos < dur * .95:
            self._onde[self._p] = pos
            partes[self._p] = round(pos / dur, 3)
        fixo = {"ultimo": self._p, "partes": dict(list(partes.items())[-200:])}
        self._onde = {**dict([x for x in self._onde.items() if x[0] not in fixo][-200:]), **fixo}
        self.parada.emit()
        grava("videos.json", self._onde)

    @Slot(result="QVariantList")
    def todos(self):
        """Sem nenhum escolhido: os videos da memoria, os mais novos primeiro."""
        l = sorted(((st.st_mtime, p) for p, st in disco.anda() if disco.tipo(p) == "vid"), reverse=True)[:60]
        return [f for f in (disco.ficha(p) for _m, p in l) if f]

    @Slot(result=str)
    def proximo(self):
        l = [f["p"] for f in self._lista]
        i = l.index(self._p) + 1 if self._p in l else 0
        return l[i] if i < len(l) else ""

    caminho = Property(str, lambda s: s._p, notify=mudou)
    url = Property(str, lambda s: QUrl.fromLocalFile(s._p).toString() if s._p else "", notify=mudou)
    nome = Property(str, lambda s: os.path.splitext(os.path.basename(s._p))[0], notify=mudou)
    lista = Property("QVariantList", lambda s: s._lista, notify=mudou)
    legendas = Property("QVariantList", lambda s: s._leg, notify=mudou)
    ultimo = Property(str, lambda s: s._onde.get("ultimo", ""), notify=parada)
    partes = Property("QVariantMap", lambda s: s._onde.get("partes", {}), notify=parada)
    onde = Property(int, lambda s: int(s._onde.get(s._p, 0)), notify=mudou)
