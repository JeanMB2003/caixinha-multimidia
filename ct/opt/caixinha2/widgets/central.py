"""Entrega os dados dos widgets ao QML. So junta: quem le e quem faz sao os outros arquivos desta pasta."""
import json
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from PySide6.QtCore import Property, QObject, Qt, QTimer, Signal, Slot

from acoes.lista import limpa
from partes.arquivos import le
from widgets import alertas, arrumacao, casa, maquinas, nativos, paginas, redes
from widgets.fonte import Fonte, anota, lembra


class Widgets(QObject):
    casaMudou = Signal()
    vozMudou = Signal()          # mudo, volume, palavra: o programa de voz contou algo novo
    alertasMudou = Signal()
    btMudou = Signal()
    wifiMudou = Signal()
    usoMudou = Signal()
    maquinasMudou = Signal()
    brilhoMudou = Signal()
    aviso = Signal(str)
    pedeSenha = Signal(str)
    _na_tela = Signal(object)

    def __init__(self, cx):
        super().__init__()
        self.cx = cx
        self._na_tela.connect(self._chega, Qt.QueuedConnection)
        self.aviso.connect(cx.aviso)
        f = lambda *a: Fonte(a[0], a[1], self._na_tela.emit, a[2], a[3])  # noqa: E731
        self.fontes = {x.nome: x for x in (f("alertas", alertas.le, 4, []), f("bt", redes.bt, 2, {"itens": []}), f("wifi", redes.wifi, 8, {"itens": []}),
                                           f("uso", maquinas.uso, 3, {"itens": [], "partes": []}), f("maquinas", maquinas.lista, 5, []))}
        self._casa_de, self._voz = (False, False), {}
        self._casa, self._nat, self._brilho, self._ddc = lembra("casa", {}), None, -1, None
        self._guarda = QTimer(self, singleShot=True, interval=15000)
        self._guarda.timeout.connect(lambda: anota("casa", self._casa))
        self._junta = QTimer(self, singleShot=True, interval=120)
        self._junta.timeout.connect(self._le_casa)
        self.casa = casa.Casa(lambda: self._na_tela.emit(self._casa_mexeu), self.aviso.emit)

    def _chega(self, f):
        nome = f()
        if nome:
            getattr(self, nome + "Mudou").emit()

    def _fora(self, f, depois=None):
        """Faz fora da tela; se der errado avisa. depois: fonte para reler."""
        def corre():
            try:
                e = f()
            except Exception as x:
                print("widget:", type(x).__name__, flush=True)
                e = "Não deu certo, tente de novo"
            if e:
                self.aviso.emit(e)
            if depois:
                self._na_tela.emit(lambda: self.fontes[depois].pede(True))
        threading.Thread(target=corre, daemon=True).start()

    @Slot(str)
    def le(self, nome):
        self.fontes[nome].pede()

    # -- casa (o motor fala muito: junta as mudancas)
    def _avisa_se(self, erro):
        if erro:
            self.aviso.emit(erro)

    def _casa_mexeu(self):
        if not self._junta.isActive():
            self._junta.start()

    def _le_casa(self):
        v = self.casa.voz.estados
        if v != self._voz:
            self._voz = v
            self.vozMudou.emit()
        d = self.casa.tudo()
        de = (True, bool(self.casa.de.ok))
        if d != self._casa or de != self._casa_de:
            self._casa, self._casa_de = d, de
            self.casaMudou.emit()
            if not self._guarda.isActive():
                self._guarda.start()

    @Slot(str)
    def toca(self, eid):
        self._avisa_se(self.casa.toca(eid))
        self._le_casa()

    @Slot(str, str)
    def renomeia(self, eid, novo):
        self._avisa_se(self.casa.renomeia(eid, novo))
        self._le_casa()

    def nomeDeFora(self, v):
        """"nome atual = nome novo"."""
        velho, tem, novo = str(v).partition("=")
        q = limpa(velho)
        e = next((a["id"] for a in self._casa.values() if q in (a["id"], limpa(a["nome"]))), "") if q and tem else ""
        if not e:
            return "use: nome atual = nome novo"
        self.renomeia(e, novo)

    @Slot(str, int)
    def brilhoLuz(self, eid, pct):
        self._avisa_se(self.casa.brilho(eid, pct))

    @Slot(str, float)
    def tomLuz(self, eid, v):
        self._avisa_se(self.casa.tom(eid, v))

    @Slot(str, str)
    def corLuz(self, eid, c):
        self._avisa_se(self.casa.cor(eid, c))

    # -- redes
    @Slot(bool)
    def ligaBt(self, v):
        self._fora(lambda: redes.bt_manda("bt_ligado", "on" if v else "off"), "bt")

    @Slot(str, str)
    def btFaz(self, comando, mac):
        if comando in ("procurar", "parear", "conectar", "desconectar"):
            self._fora(lambda: redes.bt_manda(comando, mac), "bt")

    @Slot(str, "QVariantMap")
    def wifiFaz(self, op, d):
        if op == "procurar":
            self.fontes["wifi"].pede(True)
        else:
            self._fora(lambda: redes.wifi_muda({**d, "op": op}), "wifi")

    # -- servidor
    @Slot(str, int, str)
    def maquina(self, tipo, vmid, qual):
        self._fora(lambda: maquinas.acao(tipo, vmid, qual), "maquinas")

    # -- brilho do monitor (so existe quando ele responde)
    @Slot()
    def leBrilho(self):
        import brilho
        self._ddc = self._ddc or brilho.Brilho()
        self._ddc.consulta(self._tem_brilho)

    def _tem_brilho(self, v):
        v = -1 if v is None else v
        if v != self._brilho:
            self._brilho = v
            self.brilhoMudou.emit()

    @Slot(int)
    def poeBrilho(self, v):
        if self._ddc:
            v = max(1, min(100, v))
            self._ddc.define(v)
            self._tem_brilho(max(0, min(100, v)))

    # -- relogio do mundo: [hora, diferenca] de cada fuso ("" = aqui)
    @Slot("QVariantList", result="QVariantList")
    def fusos(self, nomes):
        aqui, out = datetime.now().astimezone(), []
        for n in nomes:
            t = aqui.astimezone(ZoneInfo(n)) if n else aqui
            d = (t.utcoffset() - aqui.utcoffset()).total_seconds() / 3600
            dia = "" if t.date() == aqui.date() else " · amanhã" if t.date() > aqui.date() else " · ontem"
            out.append([t.strftime("%H:%M"), (f"{d:+g} h" if d else "").replace(".", ",") + dia])
        return out

    # -- widgets do Linux
    @Slot(str, result=bool)
    def abreNativo(self, ident):
        return nativos.abre(ident, self.cx._cores.get("painel"))

    @Slot(result="QVariantList")
    def nativos(self):
        return nativos.lista()

    # -- arrumacao da tela
    @Slot(str, int, int, result=str)
    def arrumacao(self, modo, cols, lins):
        return json.dumps(paginas.tela(modo, set(self.cx._ids()), cols, lins))

    @Slot(str, str)
    def guarda(self, modo, d):
        paginas.guarda(modo, json.loads(d))

    @Slot(str, str, int, int, result=str)
    def arrumacaoDe(self, mesa, modo, cols, lins):
        return json.dumps(paginas.tela(modo, set(self.cx._ids()), cols, lins, mesa))

    @Slot(str, str, str)
    def guardaDe(self, mesa, modo, d):
        paginas.guarda(modo, json.loads(d), mesa)

    @Slot(str, str, str, str, str, str, "QVariantList", result=bool)
    def passa(self, mesa, modo, d, mesa2, modo2, d2, uids):
        """Itens de uma tela inicial para a do outro monitor: d ja sem eles, d2 ja com eles."""
        return paginas.passa((mesa, modo, json.loads(d)), (mesa2, modo2, json.loads(d2)), [str(u) for u in uids])

    @Slot(result="QVariantList")
    def links(self):
        return arrumacao.links()

    @Slot(str)
    def abreLink(self, u):
        if u.startswith(("http://", "https://")):
            self.cx.abre_link(u)

    casaFixos = Property("QVariantList", lambda s: [x["entity_id"] for p in le("casa.json", {}).get("deck", []) for x in p if x and x.get("entity_id")], notify=casaMudou)
    casaOk = Property(bool, lambda s: s._casa_de[1], notify=casaMudou)
    aparelhos = Property("QVariantMap", lambda s: s._casa, notify=casaMudou)
    alertas = Property("QVariantList", lambda s: s.fontes["alertas"].valor, notify=alertasMudou)
    bt = Property("QVariantMap", lambda s: s.fontes["bt"].valor, notify=btMudou)
    wifi = Property("QVariantMap", lambda s: s.fontes["wifi"].valor, notify=wifiMudou)
    uso = Property("QVariantMap", lambda s: s.fontes["uso"].valor, notify=usoMudou)
    maquinas = Property("QVariantList", lambda s: s.fontes["maquinas"].valor, notify=maquinasMudou)
    brilho = Property(int, lambda s: s._brilho, notify=brilhoMudou)
