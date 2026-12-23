"""O objeto "dl" da tela: os downloads. O que esta baixando vem do Chromium (ponte.py), com pausar, continuar e cancelar;
o que ja baixou vem da pasta Downloads (arquivos/guardados.py). Pedaco parado, sem o navegador, tambem aparece e pode sair.
Estados: b baixando, p pausado, e erro, c cancelado, s pedaco parado, ok pronto, x foi para a lixeira."""
import os
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from acoes.lista import limpa
from arquivos import disco, lixeira

FICA = 8            # segundos com "Baixar de novo" ou "Desfazer" a mostra
LINHAS = 5
PARCIAL = (".crdownload", ".part", ".download", ".opdownload", ".partial")


def tam(b):
    for u, d in (("GB", 1 << 30), ("MB", 1 << 20)):
        if b >= d:
            v = b / d
            return (f"{v:.1f}" if u == "GB" or v < 10 else f"{v:.0f}").replace(".", ",") + " " + u
    return f"{max(1, round(b / 1024))} KB" if b else "0 KB"


def falta(s):
    s = max(1, round(s))
    return f"{s} s" if s < 60 else f"{round(s / 60)} min" if s < 3600 else f"{s // 3600} h {s % 3600 // 60:02} min"


class Baixas(QObject):
    mudou = Signal()

    def __init__(self, cx, nav, gd, arq):
        super().__init__(cx)
        self.cx, self.nav, self.gd, self.arq = cx, nav, gd, arq
        self._cr, self._hist, self._cancelou, self._fora, self._v = [], {}, {}, {}, {}
        self._cresce = {}          # pedaco de outro programa: (tamanho, quando mudou)
        nav.ouve("baixa", self._chegou)
        nav.ouve("falha", lambda m: cx.aviso.emit("O navegador não conseguiu fazer isso"))
        nav.mudou.connect(self._navegador)
        gd.mudou.connect(self._monta)
        self._some = QTimer(self, interval=1000)
        self._some.timeout.connect(self._monta)
        self._monta()

    def _navegador(self):
        if not self.nav.ligado:
            self._cr, self._hist = [], {}
            self.gd.atualiza()
        self._monta()

    def _chegou(self, m):
        agora, antes = time.monotonic(), {d["id"]: d["st"] for d in self._cr}
        self._cr = m.get("l") or []
        for d in self._cr:
            h = self._hist.setdefault(d["id"], [])
            if d["st"] != "b":
                h.clear()
            else:
                h.append((agora, d["f"]))
                while len(h) > 2 and agora - h[0][0] > 4:
                    h.pop(0)
            if d["st"] == "c" and antes.get(d["id"]) in ("b", "p", "e"):
                self._cancelou[d["id"]] = agora
        vivos = {d["id"] for d in self._cr}
        if {i for i, s in antes.items() if s in "bp"} - {d["id"] for d in self._cr if d["st"] in "bp"} or vivos - set(antes):
            self.gd.atualiza()       # um terminou ou comecou: olha a pasta
        self._monta()

    def _vel(self, i):
        h = self._hist.get(i) or []
        return max(0, (h[-1][1] - h[0][1]) / (h[-1][0] - h[0][0])) if len(h) > 1 and h[-1][0] > h[0][0] else 0

    def _linha(self, d):
        p, f, t, st = d["p"], d["f"], d["t"], d["st"]
        x = {"k": f"c{d['id']}", "id": d["id"], "p": p, "n": os.path.basename(p) or "Arquivo novo", "t": disco.tipo(p) if p else "arq", "st": st, "f": min(1, f / t) if t else -1}
        pct = f"{int(f / t * 100)}%" if t else tam(f)
        if st == "b":
            v = self._vel(d["id"])
            x["txt"] = " · ".join(s for s in (f"{pct} de {tam(t)}" if t else f"{pct} até agora", f"{tam(v)}/s" if v else "", f"falta {falta((t - f) / v)}" if v and t else "") if s)
        elif st == "p":
            x["txt"] = f"Pausado em {pct}" + (f" · {tam(f)} de {tam(t)}" if t else "")
        elif st == "e":
            x["txt"] = f"Parou em {pct}. " + ("Dá para continuar" if d.get("pode") else "Dá para tentar de novo")
        else:
            x["txt"] = "Cancelado"
        return x

    def _monta(self):
        agora, l = time.monotonic(), []
        self._cancelou = {i: q for i, q in self._cancelou.items() if agora - q < FICA}
        self._fora = {k: x for k, x in self._fora.items() if agora - x["quando"] < FICA}
        ativos = [d for d in self._cr if d["st"] in "bp"]
        l += [self._linha(d) for d in self._cr if d["st"] in "bpe" or d["id"] in self._cancelou]
        nomes = {os.path.basename(d["p"]) for d in self._cr}
        for f in self.gd.v["baixando"]:
            if f["n"] in nomes or (f["n"] == "Arquivo novo" and ativos) or f["p"] in self._fora:
                continue
            c = self._cresce.get(f["p"])
            if not c or c[0] != f["b"]:
                self._cresce[f["p"]] = c = (f["b"], agora if c else 0)
            anda = agora - c[1] < 6 and c[1]
            l.append({"k": f["p"], "id": 0, "p": f["p"], "n": f["n"], "t": "arq", "st": "b" if anda else "s", "f": -1,
                      "txt": f"Baixando, {tam(f['b'])} até agora" if anda else f"Parado com {tam(f['b'])}. Continue pelo Chromium"})
        l += [{**x["f"], "st": "x", "txt": "Foi para a Lixeira"} for x in self._fora.values()]
        l = l[:LINHAS]
        sobra = [f for f in self.gd.v["baixados"] if f["p"] not in self._fora][:max(0, LINHAS - len(l))]
        l += [{"k": f["p"], "id": 0, "p": f["p"], "n": f["n"], "t": f["t"], "st": "ok", "f": 1, "txt": tam(f["b"]) + " · pronto"} for f in sobra]
        soma = sum(d["t"] for d in ativos)
        v = {"linhas": l, "ativos": len(ativos), "andando": sum(d["st"] == "b" for d in ativos), "f": sum(d["f"] for d in ativos) / soma if soma and all(d["t"] for d in ativos) else -1}
        (self._some.start if self._cancelou or self._fora or any(x["st"] == "b" and not x["id"] for x in l) else self._some.stop)()
        if v != self._v:
            self._v = v
            self.mudou.emit()

    # -- o que os botoes fazem
    @Slot(str, int)
    def faz(self, o, i):
        """pausa, continua, cancela, denovo"""
        d = next((x for x in self._cr if x["id"] == i), None)
        if not d:
            return
        if not self.nav.manda(o, id=i):
            self.cx.aviso.emit("Abra o Chromium para mexer neste download")
        elif o == "cancela" and d["st"] == "e":
            resto = d["p"] + ".crdownload"
            if d["p"] and os.path.isfile(resto) and os.path.dirname(d["p"]) == disco.pasta("baixados"):
                os.unlink(resto)

    @Slot()
    def todos(self):
        """Pausa tudo; se ja esta tudo parado, continua tudo."""
        o, st = ("pausa", "b") if self._v["andando"] else ("continua", "p")
        for d in self._cr:
            if d["st"] == st:
                self.nav.manda(o, id=d["id"])

    @Slot(str)
    def apaga(self, p):
        """Para a lixeira, com desfazer na propria linha."""
        f = next((x for x in self._v["linhas"] if x["p"] == p), None)
        if not f or os.path.dirname(p) != disco.pasta("baixados"):
            return

        def depois(r):
            if isinstance(r, Exception):
                return self.cx.aviso.emit("Não consegui apagar")
            self._fora[p] = {"f": f, "la": r, "quando": time.monotonic()}
            self._monta()
            self.gd.atualiza()
            self.arq._ve_lixo()
        self.arq._fora(lambda: lixeira.joga(p), depois)

    @Slot(str)
    def desfaz(self, p):
        x = self._fora.pop(p, None)
        if x:
            self.arq.recupera([x["la"]])
            self._monta()

    # -- por fora: "downloads", "downloads pausar", "downloads continuar", "downloads cancelar filme"
    def pede(self, v):
        o, _, nome = limpa(v).partition(" ")
        if not o:
            self.cx.acoes.tela.emit("guardados", "abrir")
            return None
        o = {"pausar": "pausa", "pausa": "pausa", "continuar": "continua", "continua": "continua", "cancelar": "cancela", "cancela": "cancela"}.get(o)
        if not o:
            return "use: pausar, continuar ou cancelar (e o nome, se quiser)"
        l = [d for d in self._cr if d["st"] in {"pausa": "b", "continua": "pe", "cancela": "bpe"}[o] and nome in limpa(os.path.basename(d["p"]))]
        if not l:
            return "nenhum download assim"
        if o == "cancela" and len(l) > 1:
            return "diga o nome de qual cancelar"
        for d in l:
            self.faz(o, d["id"])
        return None

    v = Property("QVariantMap", lambda s: s._v, notify=mudou)
