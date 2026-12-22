"""Enderecos e senhas dos servicos (os arquivos sao os da interface antiga: conexoes_dados.py) e o teste de cada um.
Senha e token nunca vao para a tela: so se diz que ja existe um guardado."""
from PySide6.QtCore import Property, Signal, Slot

import conexoes_dados as cd
from ajustes.fundo import Fundo

SEGREDO = ("TOKEN", "PASS", "SENHA", "CHAVE")


class Conexoes(Fundo):
    mudou = Signal()          # aqui, e nao no Fundo (ver la)

    def __init__(self, cx):
        super().__init__(cx)
        self._teste, self._pcs = {}, []

    @Slot()
    def testa(self):
        for c in cd.CONEXOES:
            if c[6] not in ("pcs", "ponte"):
                self.fora(lambda c=c: cd.testa(c[6], cd.le_valores(c[0], c[4], c[5])), lambda r, i=c[0]: self._teste.update({i: r}))

    def _lista(self):
        out = []
        for i, nome, ic, cor, arq, campos, t in cd.CONEXOES:
            if t == "pcs":
                continue
            v = cd.le_valores(i, arq, campos)
            r = self._teste.get(i)
            out.append({"id": i, "nome": nome, "icone": ic, "cor": cor, "dica": cd.DICA.get(i, ""), "ok": bool(r and r[0]), "texto": r[1] if r else "", "ia": i == "ia",
                        "campos": [{"k": k, "nome": n, "segredo": (s := any(x in k for x in SEGREDO)), "tem": bool(v.get(k)), "v": "" if s else v.get(k, "")} for k, n, _p in campos]})
        return out

    @Slot(str, "QVariantMap")
    def grava(self, i, novos):
        c = next((c for c in cd.CONEXOES if c[0] == i), None)
        if not c:
            return
        v = cd.le_valores(i, c[4], c[5])
        v.update({k: str(x).strip().replace("\n", "") for k, x in novos.items() if k in v and str(x).strip()})
        try:
            cd.grava_valores(i, c[4], v)
        except OSError:
            return self.cx.aviso.emit("Não consegui guardar")
        self.cx.aviso.emit("Guardado. Vale depois de reiniciar a interface")
        self.fora(lambda: cd.testa(c[6], v), lambda r: self._teste.update({i: r}))
        self.mudou.emit()

    # -- computadores com o app do Windows
    @Slot()
    def lePcs(self):
        n = [{"id": h, "nome": n, "on": on} for h, n, _d, on in cd.pcs()]
        if n != self._pcs:
            self._pcs = n
            self.mudou.emit()

    @Slot(str)
    def tiraPc(self, h):
        cd.tira_pc(h)
        self.lePcs()

    lista = Property("QVariantList", _lista, notify=mudou)
    pcs = Property("QVariantList", lambda s: s._pcs, notify=mudou)
