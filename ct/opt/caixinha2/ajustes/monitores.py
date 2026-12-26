"""O objeto "mon" do QML: quais monitores existem, onde cada um esta e qual e o principal. Combinado em estudo-monitores/DIVISAO.md.

mesa = {"principal": id, "mons": [{"id" (a porta), "nome", "px": [w, h], "w", "h" (pontos, ja girado), "x", "y" (lugar na mesa, em pontos),
        "giro", "area": [x, y, w, h] (pixels usados do monitor; o resto fica preto),
        "ligado" (false: a tela existe para o Qt, mas o monitor foi desligado ou perdeu o cabo),
        "tamBom" (o recomendado para ele, como no Windows), "tam", "larga" (so do segundo: 100 = 720 pontos no lado curto; false = 16:9 com barras pretas),
        "num" (o do Identificar), "edid" (quem ele e: nao muda se trocar de porta; use para guardar coisas por monitor)}]}
A Caixinha e sempre a primeira da lista e fica em 0,0, mesmo que o principal seja outro. Com um monitor so, nada muda."""
import json
import os
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot
from PySide6.QtQml import QJSEngine

from ajustes import conjunto, modo_tela
from ajustes.toque import Conferencia
from partes import giro, vivo

PRINCIPAL = False      # a pagina so oferece escolher o principal quando a barra e os avisos seguirem mon.mesa.principal: trocar aqui
QML = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "qml")


class Contas:
    """As mesmas contas que o QML usa, chamadas daqui."""
    def __init__(self):
        self.js = QJSEngine()
        t = ""
        for a in ("monitores/monitores.js", "ajustes/Encaixe.js"):
            with open(f"{QML}/{a}", encoding="utf-8") as f:
                t += f.read() + "\n"
        r = self.js.evaluate("var C = (function () {" + t + "return { chave: chave, carrega: carrega, guarda: guarda, mesaValida: mesaValida, pontos: pontos, refaz: refaz } })()")
        if r.isError():
            raise RuntimeError(r.toString())

    def __call__(self, f, *a):
        r = self.js.evaluate(f"JSON.stringify(C.{f}({', '.join(json.dumps(x) for x in a)}))")
        if r.isError():
            raise RuntimeError(r.toString())
        return json.loads(r.toString())


class Monitores(QObject):
    mudou = Signal()
    quem = Signal()
    toqueMudou = Signal()

    def __init__(self, cx, app):
        super().__init__(cx)
        self.cx, self.app = cx, app
        self.arq = os.path.join(os.path.dirname(modo_tela.ARQ), "monitores.json")
        self._m, self._s = {"principal": "", "mons": []}, {}
        self._cima, self._teste, self._falta = set(), None, 0
        self.conta15 = QTimer(self, interval=1000)
        self.conta15.timeout.connect(self._segundo_a_menos)
        self._p, self._cand, self._viu, self._novo = modo_tela.presentes(), None, set(), {}
        self._t = Conferencia()
        self.relogioToque = QTimer(self, interval=1000)
        self.relogioToque.timeout.connect(lambda: (self._t.segundo(), self._toque_mudou()))
        self._nasceu, self._procura = time.monotonic(), None
        self.relogioProcura = QTimer(self, interval=300)
        self.relogioProcura.timeout.connect(self._procurando)
        self.vigia = QTimer(self, interval=4000)
        self.vigia.timeout.connect(self._vigia)
        self.vigia.start()
        try:
            self.conta = Contas()
        except Exception as e:      # sem as contas: lado a lado
            print("monitores:", type(e).__name__, e, flush=True)
            self.conta = None
        self.relogio = QTimer(self, singleShot=True, interval=4000)
        self.relogio.timeout.connect(self.quem)
        for s in (cx.giroMudou, cx.prefs.mudou, app.screenAdded, app.screenRemoved):
            s.connect(lambda *_: self.olha())      # direto, o QML deixa de achar o olha() sem argumento
        self.olha()

    def _quem(self, s):
        """(porta, modelo, serie). O Qt le do proprio monitor; se vier vazio, o sistema pode saber."""
        a = (s.model().strip(), s.serialNumber().strip())
        return (s.name(), *(a if any(a) else modo_tela.edid_da(s.name())))

    # -- monitor ligado ou tirado com a interface aberta. Quem poe e tira a tela e o partes/vivo.py; sem ele, so resta perguntar se reinicia
    def _vivo(self):
        """O monitor ao vivo, se estiver funcionando. Ele nasce depois do Main.qml e comeca uns 20 s depois."""
        x = getattr(self.cx, "vivo", None)
        return x if x and x.b else None

    def _oferece(self, porta):
        """Pergunta se usa este monitor. Com reinicio (so se adiantar), ou na hora quando o segundo estava desligado e o ao vivo funciona."""
        na_hora = bool(self._vivo()) and modo_tela.segunda().get("ligada") is not True
        if na_hora or modo_tela.acende(porta):
            modelo, serie = modo_tela.edid_da(porta)
            self._novo = {"porta": porta, "nome": modelo or "Segundo monitor", "edid": conjunto.chaves([(porta, modelo, serie)])[0], "vivo": na_hora}

    def _vigia(self):
        eu = self._minha()
        if bool(self._vivo()) != self._s["vivo"] or eu and self._m["mons"] and self._m["mons"][0]["id"] != eu.name():
            self.olha()
        p = modo_tela.presentes()
        if p is None or p == self._p:
            self._cand = None
        elif p != self._cand:      # monitor acordando pisca: so vale o que se repete
            self._cand = p
        elif not self._vivo() and time.monotonic() - self._nasceu < vivo.ESPERA / 1000 + 5:
            pass      # ainda nao se sabe se o ao vivo vai funcionar
        else:
            novos, self._p, self._cand = p - (self._p or set()), p, None
            telas = {s.name() for s in self.app.screens()}
            s, ao_vivo = modo_tela.segunda(), self._vivo()
            if ao_vivo and {n for n in novos - telas if not modo_tela.fora(n)} and s.get("ligada") is True:
                ao_vivo.procura()      # em geral ele ja viu; isto pega o cabo posto antes de ele comecar
            for porta in [] if ao_vivo and (s.get("ligada") is True or len(telas) > 1) else sorted(n for n in novos - telas if not modo_tela.fora(n)):
                self._oferece(porta)
                if self._novo and s.get("ligada") is not True and s.get("quem") == self._novo["edid"]:
                    self._novo = {}      # ja disseram nao para este
            if self._novo and self._novo["porta"] not in p:
                self._novo = {}
            self.mudou.emit()
            self.olha()

    def _ligado(self, porta):
        """Na NVIDIA o "desligado" pode ser leitura atrasada: so vale para quem ja apareceu ligado nesta vez."""
        p = self._p or set()
        if porta in p:
            self._viu.add(porta)
        return porta in p or porta not in self._viu

    @Slot(bool)
    def respondeNovo(self, sim):
        n, self._novo = self._novo, {}
        self.mudou.emit()
        if not n:
            return
        if sim:
            return self.ligaSegundo(True) if n["vivo"] else self._reinicia(True)
        if modo_tela.segunda().get("ligada") is not True:
            modo_tela.segunda_liga(False, n["edid"])
        self.olha()

    def _minha(self):
        """A tela onde a Caixinha esta de verdade; antes de a janela nascer, a que o sistema chama de principal."""
        w = next((w for w in self.app.topLevelWindows() if w.property("raizItem")), None) if hasattr(self.app, "topLevelWindows") else None
        return (w and w.isVisible() and w.screen()) or self.app.primaryScreen()

    def _olha(self):
        p = self._minha()
        if not p:      # nenhum monitor agora: fica o que havia
            return self._m
        telas = sorted(self.app.screens(), key=lambda s: (s.name() != p.name(), s.name()))
        q = [self._quem(s) for s in telas]
        m = conjunto.monta([(s.name(), s.size().width(), s.size().height(), x[1], k) for s, x, k in zip(telas, q, conjunto.chaves(q))],
                           (*giro.tamanho(self.cx.giro, self.cx.prefs.p["tela_escala"], p), self.cx.giro))
        for i, x in enumerate(m["mons"]):
            x["ligado"] = not i or self._ligado(x["id"])
            x["tamBom"] = int(os.environ.get("CX_TAM_BOM") or 0) or conjunto.tam_bom(modo_tela.edid_cru(x["id"]), *x["px"])
        if len(telas) < 2 or not self.conta:
            return m
        try:
            todas = conjunto.le(self.arq)
            if self._teste:
                todas = conjunto.poe_cada(todas, *self._teste)
            return conjunto.arruma(conjunto.veste(m, todas, self.conta), todas, self.conta)
        except Exception as e:
            print("monitores:", type(e).__name__, e, flush=True)
            return m

    def _segundo(self):
        """tem: ha o que mostrar na pagina; ligada: pedido para acender; ativa: aceso de verdade; vivo: liga e procura sem reiniciar."""
        m, ao_vivo = self._m["mons"], bool(self._vivo())
        if len(m) > 1:
            return {"tem": True, "ligada": True, "ativa": m[1]["ligado"], "nome": m[1]["nome"], "vivo": ao_vivo}
        achado = modo_tela.outro()
        nome = achado or conjunto.nome_do_outro(conjunto.le(self.arq), m[0]["edid"] if m else "")
        return {"tem": achado is not None or os.path.exists(modo_tela.SEGUNDA), "ligada": modo_tela.segunda().get("ligada") is True, "ativa": False, "nome": nome or "Segundo monitor", "vivo": ao_vivo}

    @Slot()
    def olha(self):
        antes = self._m, self._s
        self._m = self._olha()
        self._s = self._segundo()
        if (self._m, self._s) != antes:
            self.mudou.emit()

    def _guarda(self, m):
        try:
            d = self.conta and conjunto.guarda(conjunto.le(self.arq), m, self.conta)
            if d:
                conjunto.grava(self.arq, d)
            return bool(d)
        except Exception as e:
            print("monitores:", type(e).__name__, e, flush=True)
            return False

    @Slot(str, str, result=bool)
    def aplica(self, lugares, principal):
        """lugares: JSON.stringify([{id, x, y}])."""
        try:
            m = conjunto.troca(self._m, json.loads(lugares), principal)
        except ValueError:
            m = None
        ok = bool(m) and self._guarda(m)
        if not ok:
            self.cx.aviso.emit("Não consegui guardar a posição dos monitores")
        self.olha()
        return ok

    def _um(self, edid):
        """O monitor da lista com este edid; vazio = o primeiro alem da Caixinha."""
        return next((x for x in self._m["mons"][1:] if not edid or x["edid"] == edid), None)

    # -- tamanho e orientacao de cada um dos outros: valem na hora, sem reiniciar, e so ficam se alguem confirmar em 15 s
    @Slot(int, int, bool)
    @Slot(int, int, bool, str)
    def veste(self, giro, tam, larga, edid=""):
        m = self._um(edid)
        if not m or giro not in (0, 90, 270) or not conjunto.MENOR <= tam <= conjunto.MAIOR or (giro, tam, larga) == (m["giro"], m.get("tam"), m.get("larga")):
            return
        self._teste, self._falta = (m["edid"], giro, tam, larga), 15
        self.conta15.start()
        self.olha()
        self.quem.emit()

    def _segundo_a_menos(self):
        self._falta -= 1
        if self._falta <= 0:
            return self.mantem(False)
        self.quem.emit()

    @Slot(bool)
    def mantem(self, sim):
        t, self._teste, self._falta = self._teste, None, 0
        self.conta15.stop()
        if t and sim:
            try:
                conjunto.grava(self.arq, conjunto.poe_cada(conjunto.le(self.arq), *t))
            except OSError:
                self.cx.aviso.emit("Não consegui guardar. A tela voltou como era")
        self.olha()
        self.quem.emit()

    # -- conferir o toque
    def _toque_mudou(self):
        if self._t.fase in ("", "fim"):
            self.relogioToque.stop()
        self.toqueMudou.emit()

    @Slot()
    def confereToque(self):
        self._t.comeca(sum(1 for m in self._m["mons"] if m["ligado"] and m["id"] in self._cima) or 1)
        self.relogioToque.start()
        self.toqueMudou.emit()

    @Slot(int, float, float, float, float)
    def tocou(self, tela, x, y, w, h):
        self._t.toca(tela, x, y, w, h)
        self._toque_mudou()

    @Slot()
    def toqueSai(self):
        self._t.sai()
        self._toque_mudou()

    @Slot(str)
    def poeCima(self, porta):
        """O PorCima.qml avisa que esta nesta tela: so ai o Identificar tem onde aparecer, e a tela sabe girar."""
        self._cima.add(porta)
        self.quem.emit()

    @Slot()
    def identifica(self):
        self.relogio.start()
        self.quem.emit()

    @Slot()
    def procura(self):
        """Pergunta a placa se ha monitor novo, sem reiniciar. A resposta chega em uns 3 s."""
        x = self._vivo()
        if self._procura or not x:
            return
        self._procura = (x.v, len(self._m["mons"]), time.monotonic())
        x.procura()
        self.relogioProcura.start()
        self.quem.emit()

    def _procurando(self):
        x, (v, n, t) = self._vivo(), self._procura
        if x and x.v == v and time.monotonic() - t < 10:
            return
        self.relogioProcura.stop()
        self._procura = None
        respondeu = bool(x) and x.v != v
        self.olha()
        telas = {s.name() for s in self.app.screens()}
        fora = sorted(k for k, on in x.lista().items() if on and k not in telas and not modo_tela.fora(k)) if respondeu else []
        if not respondeu:
            self.cx.aviso.emit("A placa de vídeo não respondeu. Tente de novo")
        elif len(self._m["mons"]) > n:
            pass      # ele acendeu: nao precisa dizer
        elif fora and modo_tela.segunda().get("ligada") is True:      # esta la e a tela nao abriu: ultimo recurso
            self._oferece(fora[0])
            if not self._novo:
                self.cx.aviso.emit("O monitor está ligado, mas a imagem não abriu")
        elif fora:
            self.cx.aviso.emit(f"Achei {modo_tela.edid_da(fora[0])[0] or 'um monitor'}. Toque em Ligar para usar")
        else:
            self.cx.aviso.emit("Nenhum monitor novo. Veja se ele está ligado e se o cabo está firme")
        self.mudou.emit()
        self.quem.emit()

    @Slot(bool)
    def ligaSegundo(self, sim):
        """Com o ao vivo, na hora. Sem ele quem chama ja perguntou: a interface reinicia e os apps fecham."""
        if not self._vivo():
            return self._reinicia(sim)
        m = self._m["mons"]
        if len(m) > 1:
            self._guarda(self._m)      # para saber o nome dele depois de apagado
        if not modo_tela.segunda_liga(sim, m[1]["edid"] if len(m) > 1 else ""):
            return self.cx.aviso.emit("Não consegui guardar. Nada mudou")
        self.olha()
        if sim:
            self.procura()
        elif len(m) > 1:
            QTimer.singleShot(0, self, lambda: self._tira(m[1]["id"]))      # fora do toque: o botao pode estar na tela que vai sair

    @Slot(str)
    def desligaUm(self, edid):
        """So este: os outros continuam. O ultimo desliga tudo, como sempre."""
        m = self._um(edid)
        if not m or len(self._m["mons"]) < 3 or not self._vivo():
            return self.ligaSegundo(False)
        self._guarda(self._m)
        if not modo_tela.poe_fora(m["id"], True):
            return self.cx.aviso.emit("Não consegui guardar. Nada mudou")
        QTimer.singleShot(0, self, lambda: self._tira(m["id"]))

    @Slot(str)
    def ligaUm(self, porta):
        x = self._vivo()
        if modo_tela.poe_fora(porta, False) and x:
            QTimer.singleShot(0, self, lambda: (x.poe(porta), self.olha()))

    def _apagados(self):
        """Com cabo, mas desligados um a um em Ajustes."""
        aqui = {m["id"] for m in self._m["mons"]}
        return [{"porta": n, "nome": modo_tela.edid_da(n)[0] or "Monitor"} for n in sorted(modo_tela.presentes() or ()) if n not in aqui and modo_tela.fora(n)]

    def _tira(self, porta):
        x = self._vivo()
        try:
            if x:
                x.tira(porta)
        except Exception as e:
            print("monitores:", type(e).__name__, e, flush=True)
        if any(s.name() == porta for s in self.app.screens()):
            self.cx.aviso.emit("Não consegui apagar o monitor agora. Ele fica desligado quando a interface reiniciar")
        self.olha()

    def _reinicia(self, sim):
        from ajustes import energia
        if len(self._m["mons"]) > 1:
            self._guarda(self._m)      # para saber o nome dele depois de apagado
        m = self._m["mons"]
        if modo_tela.segunda_liga(sim, m[1]["edid"] if len(m) > 1 else ""):
            energia.interface(self.cx)
        else:
            self.cx.aviso.emit("Não consegui guardar. Nada mudou")

    mesa = Property("QVariantMap", lambda s: s._m, notify=mudou)
    segundo = Property("QVariantMap", lambda s: s._s, notify=mudou)
    apagados = Property("QVariantList", _apagados, notify=mudou)
    testando = Property(str, lambda s: next((m["nome"] for m in s._m["mons"] if s._teste and m["edid"] == s._teste[0]), ""), notify=quem)
    novo = Property("QVariantMap", lambda s: s._novo, notify=mudou)
    temCima = Property(bool, lambda s: bool(s._cima), notify=quem)
    segueVeste = Property(bool, lambda s: len(s._m["mons"]) > 1 and all(m["id"] in s._cima for m in s._m["mons"][1:]), notify=quem)
    toque = Property("QVariantMap", lambda s: s._t.estado(), notify=toqueMudou)
    falta = Property(int, lambda s: s._falta, notify=quem)
    procurando = Property(bool, lambda s: bool(s._procura), notify=quem)
    temPrincipal = Property(bool, lambda s: PRINCIPAL, constant=True)
    identificando = Property(bool, lambda s: s.relogio.isActive(), notify=quem)
