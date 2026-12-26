#!/usr/bin/env python3
"""Ajustes > Tela (com os monitores), Recursos especiais, Assistente e a busca, e o Identificar em telas virtuais: a pagina, o objeto mon e os arquivos sao os de verdade; o resto da interface e de mentira. Nada reinicia.
Rodar no Linux com sway e PySide6 (cerca de 30 s):

    python3 testes/pagina_monitores.py pasta-das-fotos [pasta-do-codigo]"""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
C2 = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else AQUI + "/../ct/opt/caixinha2")
FOTOS = os.path.abspath(sys.argv[1])
CASO = os.environ.get("CX_CASO")

if not CASO:
    ruins = 0
    for caso, telas in (("dois", 2), ("um", 1)):
        with tempfile.TemporaryDirectory(prefix="cxmon-") as t:
            with open(t + "/sway", "w") as f:
                # o Qt poe a ultima saida criada como a primeira: com duas, a Caixinha e a HEADLESS-2
                f.write(f"output HEADLESS-{telas} mode 720x1280 position 0 0\n" + ("output HEADLESS-1 mode 2560x1080 position 720 0\n" if telas > 1 else "") + "default_border none\nfocus_on_window_activation focus\n"
                        f"exec sh -c '{sys.executable} -B {os.path.abspath(__file__)} {FOTOS} {C2} > {t}/log 2>&1; swaymsg exit'\n")
            amb = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "DISPLAY", "SWAYSOCK")}
            amb.update(XDG_RUNTIME_DIR=t, CX_VAR=t, CX_DRM=t + "/drm", CX_GIRO="0", CX_VIVO_ESPERA="-5000", CX_CASO=caso, WLR_BACKENDS="headless", WLR_HEADLESS_OUTPUTS=str(telas), WLR_LIBINPUT_NO_DEVICES="1", WLR_RENDERER="pixman",
                       LIBSEAT_BACKEND="noop", LIBGL_ALWAYS_SOFTWARE="1", __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/50_mesa.json", QT_QPA_PLATFORM="wayland",
                       QT_WAYLAND_DISABLE_WINDOWDECORATION="1", QT_QUICK_CONTROLS_STYLE="Basic", LANG="pt_BR.UTF-8")
            try:
                r = subprocess.run(["dbus-run-session", "sway", "-c", t + "/sway"], env=amb, timeout=75, capture_output=True, text=True).stderr[-600:]
            except subprocess.TimeoutExpired:
                r = "demorou"
            s = open(t + "/log").read() if os.path.exists(t + "/log") else "nao abriu " + r
            print(f"== {caso}\n{s}")
            ruins += "falhas: 0" not in s
    sys.exit(bool(ruins))

sys.path.insert(0, C2)
from PySide6.QtCore import Property, QEvent, QObject, QPointF, Qt, QTimer, Signal, Slot, QUrl  # noqa: E402
from PySide6.QtGui import QEventPoint, QGuiApplication, QInputDevice, QMouseEvent, QPointingDevice, QTouchEvent  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuick import QQuickItem, QQuickWindow  # noqa: E402,F401
import types  # noqa: E402

VAR = os.environ["CX_VAR"]
reinicios = []
sys.modules["ajustes.energia"] = types.SimpleNamespace(interface=lambda cx: reinicios.append(1))      # aqui nada reinicia
import ajustes  # noqa: E402
ajustes.energia = sys.modules["ajustes.energia"]
from ajustes import modo_tela, monitores  # noqa: E402
from ajustes.monitores import Monitores  # noqa: E402


class Prefs(QObject):
    mudou = Signal()
    p = {"tela_escala": {"pe": 100, "deitada": 80}}


class Cx(QObject):
    giroMudou, aviso, mudou, vozMudou = Signal(), Signal(str), Signal(), Signal()
    giro = 0
    cores = Property("QVariantMap", lambda s: {}, notify=mudou)


QML = b"""import QtQuick
import QtQuick.Window
import "."
import "ajustes"
import "monitores"
Window { id: jan; visible: false; width: 720; height: 1280; color: "#12161d"
    QtObject { id: aj; objectName: "aj"; property var v: ({ escala: 1, d: {}, notif_lugar: "cima", notif_tam: "m", cantos_retos: ["ausente"] }); function muda(k, x) { v = Object.assign({}, v, { [k]: x }) } property bool temPin: false; property bool calado: false }
    QtObject { id: descansa; property bool aberto: false }
    QtObject { id: red; property var cabo: ({ on: true }); function le() {} }
    QtObject { id: wd; property var wifi: ({}); property var bt: ({}); property int brilho: 60; function poeBrilho(x) {} function le(x) {} }
    QtObject { id: con; property var pcs: []; property string erro; function lePcs() {} }
    QtObject { id: som; property string atual; property bool temKronos: true; property bool kronos: true; function le() {} function poeKronos(v) {} }
    QtObject { id: hv; property var mic: ({ boost: 1 }); property var v: ({}); property var vozes: ({ lista: [], atual: "" }); property real nivel: -1; property string teste; property bool falando: false; function leVozes() {} }
    QtObject { id: dq; property var v: ({ guardou: [0] }); property bool ligado: true; property int abertos: 0; function abre(s) { abertos += s ? 1 : -1 } }
    QtObject { id: pes; property var estado: ({}); property int total: 9; property var cad: ({}); function le() {} }
    QtObject { id: web; objectName: "web"; property var e: ({ tem: true, pode: true, ligada: true, indo: false, quer: false, ip: "192.0.2.10", porta: "8090" }); property var pediu: []; function le() {} function liga(v) { pediu = pediu.concat([v]); e = Object.assign({}, e, { ligada: v }) } }
    QtObject { id: ssh; objectName: "ssh"; property var e: ({ tem: true, bloqueado: false, outras: false, indo: false, uso: [{ nome: "PC de exemplo", ate: 1766702700 }] }); function le() {} function bloqueia(v) { e = Object.assign({}, e, { bloqueado: v, uso: [] }) } }
    QtObject { id: fp; objectName: "fp"; property var e: ({ porta: 2121, ip: "192.0.2.10", ligado: true, usuario: "caixinha", pastas: {} }); property string senha; property var pastas: ["Downloads"]; property var olham: ({}); function vendo(q, s, i) { var o = Object.assign({}, olham); if (s) o[q] = i; else delete o[q]; olham = o } function muda(j) { e = Object.assign({}, e, JSON.parse(j)) } function onde(n) { return n } }
    QtObject { id: arq; function vai(p) {} } QtObject { id: acoes; property var fez: []; function faz(n, v) { fez = fez.concat([n + " " + v]) } }
    QtObject { id: par; function linkCasa() {} }
    QtObject { id: est; property var c: ({}); property var papeis: []; property var misturas: []; property int escolhida: -1; function relista() {} }
    QtObject { id: sis; objectName: "sis"; property var copias: []; function modos() { return { lista: ["1920x1080", "1280x720"], dele: "1920x1080", atual: "" } } function taxas(p) { return { lista: [75, 60, 50], agora: 60, escolhida: 0 } } property real hzVez: 1; property var pediu: null; function poeTaxa(p, h) { pediu = [p, h] } property bool telinhaIgual: true }
    Item { id: raiz; objectName: "raiz"; anchors.fill: parent; property color realce: "#8AB4F8"; property color sobreRealce: "#10233F"; property color painel: "#1C222B"; property color barraCor: "#101418"; property var apps: []; property string hora: "12:00"; property string dia: "sexta"
        property bool paisagem: false; property int lixo: 0; property var icones: ({}); property bool teclado: false; property real pe: height; property real areaH: height
        function simples(s) { return s.toLowerCase() } function devolveFoco() {} function avisa(t) {} function pergunta(t, x, b, f) { confirma.abre(t, x, b, f) }
        Ajustes { id: pag; objectName: "ajustes"; width: solto ? 470 : parent.width; height: parent.height; ja: true }
        Confirma { id: confirma; z: 9.8 }
        PorCima { anchors.fill: parent; z: 99; monitor: Screen.name } } }
"""
def placa(**saidas):
    """A placa de mentira: DP4="LG" = com monitor; None = sem."""
    with open(f"{VAR}/tela-modo", "w") as f:
        f.write("hdmi HDMI-A-3 card2")
    for n, nome in {"HDMI3": "MINI-HDMI", **saidas}.items():
        d = f"{VAR}/drm/card2-" + {"HDMI3": "HDMI-A-3", "DP4": "DP-4"}[n]
        os.makedirs(d, exist_ok=True)
        with open(d + "/status", "w") as f:
            f.write("connected" if nome else "disconnected")
        with open(d + "/edid", "wb") as f:
            b = bytearray(b"\0" + b"\xff" * 6 + bytes(121))
            b[72:90] = b"\0\0\0\xfc\0" + ((nome or "") + "\n").encode().ljust(13)
            f.write(b if nome else b"")
    mon._vigia()


class Vivo:
    b, v, pedidos, tem = 1, 0, 0, {}

    def procura(self):
        self.pedidos += 1
        return True

    def tira(self, porta):
        self.tirou = porta

    def lista(self):
        return self.tem


OUTRA = b"""import QtQuick
import QtQuick.Window
import "monitores"
Window { QtObject { id: aj; property var v: ({ escala: 1 }) } QtObject { id: raiz; property color realce: "#8AB4F8"; property color sobreRealce: "#10233F" } color: "#0E3B2E"; flags: Qt.FramelessWindowHint; PorCima { anchors.fill: parent; monitor: Screen.name } }"""

ruim = 0


def v(n, ok, x=""):
    global ruim
    ruim += not ok
    print("ok    " if ok else "FALHOU", n, x, flush=True)


app = QGuiApplication(sys.argv[:1])
cx = Cx()
cx.prefs = Prefs(cx)
avisos = []
ditos = []
cx.aviso.connect(lambda s: (ditos.append(s), print("aviso:", s, flush=True)))
NOMES = {"HEADLESS-1": ("LG HDR WFHD", "2")} if CASO == "dois" else {}      # tela virtual nao tem EDID
Monitores._quem = lambda self, s: (s.name(), *NOMES.get(s.name(), ("MINI-HDMI", "1")))
mon = Monitores(cx, app)
m = QQmlApplicationEngine()
m.warnings.connect(lambda l: avisos.extend(x.toString() for x in l))
for n, o in (("cx", cx), ("mon", mon)):
    m.rootContext().setContextProperty(n, o)
base = QUrl.fromLocalFile(C2 + "/qml/teste.qml")
m.loadData(QML, base)
if not m.rootObjects():
    print("nao carregou", avisos, "falhas: 1", flush=True)
    sys.exit(1)
j1 = m.rootObjects()[0]
j1.setScreen(app.primaryScreen())
j1.setGeometry(j1.screen().geometry())
j1.showFullScreen()
pag = j1.findChild(QQuickItem, "ajustes")


def onde(j):      # em qual tela virtual a janela caiu de verdade, e nao em qual foi pedida
    return j.screen().name()


def itens(i=None):
    for f in (i or j1.contentItem()).childItems():
        if f.isVisible():
            yield f
            yield from itens(f)


def textos(cont=None):
    return [str(i.property("text")) for i in itens(cont) if i.property("text")]


def acha(t, n=0):
    l = [i for i in itens() if str(i.property("text") or "") == t]
    return l[n] if len(l) > n else None


def rola(l):
    """Leva a linha para a vista, pelo mesmo caminho da busca."""
    pag.setProperty("linha", l)
    pag.acende()


def liga_chave(linha):
    i = next(x for x in itens(pag) if x.objectName() == "l:" + linha)
    p = i.mapToScene(QPointF(i.width() - 25, i.height() / 2))
    mouse(QEvent.MouseButtonPress, p.x(), p.y())
    mouse(QEvent.MouseButtonRelease, p.x(), p.y())


def qml(n, p):
    x = j1.findChild(QObject, n).property(p)
    return x.toVariant() if hasattr(x, "toVariant") else x


def mouse(tipo, x, y):
    p = QPointF(x, y)
    b = Qt.NoButton if tipo == QEvent.MouseMove else Qt.LeftButton
    app.sendEvent(j1, QMouseEvent(tipo, p, p, b, Qt.NoButton if tipo == QEvent.MouseButtonRelease else Qt.LeftButton, Qt.NoModifier))


def meio(i):
    p = i.mapToScene(QPointF(i.width() / 2, i.height() / 2))
    return p.x(), p.y()


def toca(t, n=0):
    i = acha(t, n)
    v(f"achou '{t}'", bool(i))
    if i:
        mouse(QEvent.MouseButtonPress, *meio(i))
        mouse(QEvent.MouseButtonRelease, *meio(i))


VIDRO = QPointingDevice("vidro", 77, QInputDevice.DeviceType.TouchScreen, QPointingDevice.PointerType.Finger, QInputDevice.Capability.Position, 5, 0)


def dedo(x, y):
    for tipo, st in ((QEvent.TouchBegin, QEventPoint.State.Pressed), (QEvent.TouchEnd, QEventPoint.State.Released)):
        app.sendEvent(j1, QTouchEvent(tipo, VIDRO, Qt.NoModifier, [QEventPoint(1, st, QPointF(x, y), QPointF(x, y))]))


def arrasta(t, dx, dy):
    x, y = meio(acha(t))
    mouse(QEvent.MouseButtonPress, x, y)
    for k in range(1, 9):
        mouse(QEvent.MouseMove, x + dx * k / 8, y + dy * k / 8)
    mouse(QEvent.MouseButtonRelease, x + dx, y + dy)


def foto(n, i=0):
    subprocess.run(["grim", "-o", mon.mesa["mons"][i]["id"], f"{FOTOS}/{n}.png"], check=False)


def arq(n):
    try:
        with open(f"{VAR}/{n}.json") as f:
            return json.load(f)
    except OSError:
        return None


def lugares():
    return [(x["x"], x["y"]) for x in mon.mesa["mons"]]


def dois():
    v("dois monitores", len(mon.mesa["mons"]) == 2, mon.mesa)
    v("cada janela na sua tela", (onde(j1), onde(j2)) == tuple(x["id"] for x in mon.mesa["mons"]), (onde(j1), onde(j2)))
    v("comeca lado a lado", lugares() == [(0, 0), (720, 0)])
    v("os dois tem quem sao", len({x["edid"] for x in mon.mesa["mons"]}) == 2)
    nome = mon.mesa["mons"][1]["nome"]
    foto("lista-dois")
    v("a lista nao tem mais Monitores, e Tela diz quais sao", "Monitores" not in textos() and any(nome in x for x in textos()), textos())
    pag.vai("monitores")      # o endereco antigo
    yield 900
    foto("dois")
    v("endereco antigo abre Tela, com a Caixinha escolhida", pag.property("pag") == "tela" and {"Brilho", "Orientação", "Resolução", "Escala", "Identificar", "Vale para todos"} <= set(textos()), textos())
    v("sem as linhas que sairam", not {"Posição", "Tamanho das coisas", "Tela da Caixinha", "Monitor principal"} & set(textos()))
    v("a taxa aparece, com a de agora", "Taxa de atualização" in textos() and "Automática, 60 Hz" in textos(), textos())
    foto("taxa")
    toca("Taxa de atualização")
    yield 500
    v("so as taxas que o monitor aceita", {"Automática", "75 Hz", "60 Hz", "50 Hz"} <= set(textos()) and "144 Hz" not in textos(), textos())
    foto("taxa-escolha")
    toca("75 Hz")
    yield 500
    v("troca na hora, sem pergunta de reiniciar", not any("reinicia" in x for x in textos()), textos())
    v("pediu a taxa certa", qml("sis", "pediu")[1] == 75, qml("sis", "pediu"))
    pag.vai("displays")      # os cantos moram em Janelas
    yield 800
    v("cantos em Janelas: os apps e o monitor", {"Arredondar os apps", "Arredondar o monitor"} <= set(textos()), textos())
    # e a escolha do monitor dos avisos
    pag.vai("notif")
    yield 800
    rola("avm")
    yield 400
    v("Avisos em qual monitor, com dois", {"Avisos em qual monitor", "No principal: MINI-HDMI"} <= set(textos()), textos())
    foto("avisos-qual")
    pag.vai("tela")
    yield 800
    v("nada guardado so de olhar", arq("monitores") is None)
    arrasta("2", -420, 0)
    yield 400
    v("em rascunho: nada mudou ainda", lugares()[1] == (720, 0) and arq("monitores") is None)
    v("Aplicar preso embaixo", acha("Aplicar") and meio(acha("Aplicar"))[1] > 1180, textos())
    v("arrastar escolhe: sem brilho, que o segundo nao aceita", "Brilho" not in textos() and "Usar este monitor" in textos())
    foto("dois-rascunho")
    toca("Desfazer")
    yield 400
    v("desfez", lugares()[1] == (720, 0) and "Aplicar" not in textos(), textos())
    arrasta("2", -420, 0)
    yield 300
    toca("Aplicar")
    yield 400
    v("aplicou a esquerda", lugares()[1][0] == -1706, lugares())
    v("o principal nao mudou, e a escolha esta escondida", mon.mesa["principal"] == mon.mesa["mons"][0]["id"] and not monitores.PRINCIPAL and "Monitor principal" not in textos())
    v("a Caixinha segue a primeira da lista", mon.mesa["mons"][0]["nome"] == "MINI-HDMI")
    d = arq("monitores")
    v("guardou pelo monitor, nao pela porta", "HEADLESS-1" not in json.dumps(d) and "LG HDR WFHD" in json.dumps(d), d)
    foto("dois-aplicado")
    outro = Monitores(cx, app)
    v("depois de reiniciar continua igual", outro.mesa == mon.mesa)
    cx.giro = 90      # a Caixinha virou
    cx.giroMudou.emit()
    v("a Caixinha virou: o outro continua a esquerda", mon.mesa["mons"][0]["w"] == 1600 and lugares()[1][0] == -1706, mon.mesa["mons"][0]["w"])
    cx.giro = 0
    cx.giroMudou.emit()
    pag.setProperty("solto", True)
    yield 500
    foto("dois-solto")
    pag.setProperty("solto", False)
    yield 300
    toca("Identificar")
    yield 500
    v("numero nas duas telas", mon.identificando and "2" in textos(j2.contentItem()) and nome in textos(j2.contentItem()), textos(j2.contentItem()))
    foto("identificar-1")
    foto("identificar-2", 1)
    yield 3900
    v("o numero some sozinho", not mon.identificando and not textos(j2.contentItem()))
    # tamanho e orientacao do segundo: na hora, e so ficam se alguem confirmar
    antes, guardado = mon.mesa, arq("monitores")
    toca("Orientação")
    yield 500
    foto("dois-orientacao")
    toca("Vertical")
    yield 500
    foto("dois-manter")
    v("virou na hora, ainda sem guardar", [mon.mesa["mons"][1][k] for k in ("giro", "w", "h")] == [270, 720, 1706] and arq("monitores") == guardado, mon.mesa["mons"][1])
    v("pergunta e conta", any(x.startswith("Ele volta sozinho como era em 1") for x in textos()))
    v("continua do mesmo lado", lugares()[1][0] == -720, lugares())
    mon._falta = 1
    yield 1500
    v("sem resposta: voltou como era", mon.mesa == antes and not mon.falta and arq("monitores") == guardado)
    mon.veste(90, 80, True)
    yield 400
    toca("Manter")
    yield 400
    foto("dois-vertical")
    v("manteve e guardou por monitor", mon.mesa["mons"][1]["giro"] == 90 and list(arq("monitores")["cada"].values()) == [{"giro": 90, "tam": 80, "larga": True}], arq("monitores"))
    v("depois de reiniciar continua igual (giro)", Monitores(cx, app).mesa == mon.mesa)
    v("a Caixinha nao mudou nada", mon.mesa["mons"][0] == antes["mons"][0])
    mon.veste(0, 100, True)
    mon.mantem(True)
    yield 200
    toca("Resolução")
    yield 500
    foto("dois-resolucao")
    toca("1920 × 1080")
    yield 500
    toca("Manter")
    yield 400
    foto("dois-full-hd")
    v("1920x1080 no meio do ultrawide", mon.mesa["mons"][1]["area"] == [320, 0, 1920, 1080] and mon.mesa["mons"][1]["w"] == 1280 and "1920 × 1080, com barras pretas" in textos(), mon.mesa["mons"][1])
    mon.veste(0, 100, True)
    mon.mantem(True)
    v("voltou ao normal", mon.mesa == antes)
    # conferir o toque, com um dedo de mentira
    rola("toque")
    yield 400
    toca("Conferir o toque")
    yield 400
    foto("toque-1")
    foto("toque-2", 1)
    v("uma tela por vez", "Toque aqui" in textos() and "Espere" in textos(j2.contentItem()), textos(j2.contentItem()))
    mouse(QEvent.MouseButtonPress, 360, 300)
    mouse(QEvent.MouseButtonRelease, 360, 300)
    yield 100
    v("mouse nao conta como dedo", mon.toque["fase"] == "aqui")
    dedo(360, 300)
    yield 200
    v("o dedo passou para os cantos", mon.toque["fase"] == "cantos", mon.toque)
    # daqui em diante a posicao vai direto: o dedo criado pelo Python chega ao QML sempre em 0,0 (o Qt so a preenche no caminho interno dele)
    mon.tocou(0, 600, 600, 720, 1280)
    yield 200
    foto("toque-canto")
    v("fora do alvo: mostra onde caiu", mon.toque["canto"] == 0 and mon.toque["ponto"] == [600, 600], mon.toque)
    for p in ((70, 70), (650, 70), (650, 1210), (70, 1210)):
        mon.tocou(0, *p, 720, 1280)
    yield 200
    v("Caixinha certa, vez da outra", mon.toque["vez"] == 1 and "Toque aqui" in textos(j2.contentItem()), mon.toque)
    mon._t.falta = 1
    yield 1300
    foto("toque-fim")
    v("ninguem tocou: sem toque, e nada muda", mon.toque["r"] == ["ok", "sem"] and "Toque certo" in textos() and "Sem toque" in textos(j2.contentItem()), mon.toque)
    toca("Pronto")
    yield 300
    v("fechou nas duas", not mon.toque["fase"] and not textos(j2.contentItem()))
    # o segundo foi desligado no botao, ou perdeu o cabo
    p0, eu, o = modo_tela.presentes, mon.mesa["mons"][0]["id"], mon.mesa["mons"][1]["id"]
    modo_tela.presentes = lambda: {eu}
    mon._vigia(); mon._vigia()
    v("nunca visto ligado: nao acredita no desligado", mon.mesa["mons"][1]["ligado"])
    modo_tela.presentes = lambda: {eu, o}
    mon._vigia(); mon._vigia()
    modo_tela.presentes = lambda: {eu}
    mon._vigia()
    v("piscou uma vez: espera confirmar", mon.mesa["mons"][1]["ligado"])
    mon._vigia()
    yield 200
    v("sem sinal: ligado = false, e a pagina diz", not mon.mesa["mons"][1]["ligado"] and any(x.startswith("Sem resposta") for x in textos()))
    modo_tela.presentes = lambda: {eu, o}
    mon._vigia(); mon._vigia()
    yield 200
    v("voltou, sem perguntar nada", mon.mesa["mons"][1]["ligado"] and not mon.novo and not reinicios)
    modo_tela.presentes = p0
    rola("usar")
    yield 2800
    liga_chave("usar")
    yield 400
    foto("dois-aviso")
    v("avisa antes, e ainda nao mexeu", any("reinicia e fecha os apps" in x for x in textos()) and not reinicios and arq("segunda-tela") is None)
    toca("Desligar")
    yield 400
    v("desligou e pediu o reinicio", reinicios == [1] and arq("segunda-tela") == {"ligada": False, "tenta": 0, "quem": mon.mesa["mons"][1]["edid"]}, arq("segunda-tela"))
    reinicios.clear()
    modo_tela.segunda_liga(True)
    cx.vivo = Vivo()
    mon._vigia()
    yield 200
    liga_chave("usar")
    yield 400
    foto("dois-ao-vivo")
    v("com o ao vivo a pergunta nao fala em reiniciar", any(x.startswith("As janelas dele vêm") for x in textos()) and not any("reinicia" in x for x in textos()))
    toca("Desligar")
    yield 300
    v("com o ao vivo: apaga na hora, sem reiniciar", cx.vivo.tirou == mon.mesa["mons"][1]["id"] and not reinicios and arq("segunda-tela")["ligada"] is False and not any("reinicia e fecha" in x for x in textos()))
    v("a tela nao saiu: diz a verdade", ditos[-1].startswith("Não consegui apagar"), ditos[-1:])


def um():
    v("um monitor", len(mon.mesa["mons"]) == 1)
    foto("lista-um")
    v("a lista nova", {"Recursos especiais", "Assistente de voz", "Janelas"} <= set(textos()) and not {"Monitores", "Telinha e PC"} & set(textos()), textos())
    pergunta = lambda t="Usar o monitor": [x for x in textos() if x.startswith(t)]
    placa(DP4=None); placa()
    v("nada novo: nao pergunta", not mon.novo)
    placa(DP4="TV DA SALA"); placa(DP4="TV DA SALA")
    yield 500
    foto("um-monitor-novo")
    v("ligou um monitor: pergunta pelo nome dele, sem reiniciar", pergunta() == ["Usar o monitor TV DA SALA?"] and not reinicios, pergunta())
    toca("Cancelar")
    yield 400
    v("cancelou: fica como esta", not pergunta() and not reinicios and arq("segunda-tela")["ligada"] is False, arq("segunda-tela"))
    placa(DP4=None); placa(DP4=None); placa(DP4="TV DA SALA"); placa(DP4="TV DA SALA")
    yield 300
    v("o mesmo de novo: nao insiste", not pergunta())
    placa(DP4=None); placa(DP4=None); placa(DP4="OUTRO"); placa(DP4="OUTRO")
    yield 400
    v("outro monitor: pergunta", pergunta() == ["Usar o monitor OUTRO?"])
    placa(DP4=None); placa(DP4=None)
    yield 400
    v("tirou antes de responder: a pergunta some", not pergunta())
    placa(DP4="OUTRO"); placa(DP4="OUTRO")
    yield 400
    toca("Usar")
    yield 400
    v("aceitou: guarda e reinicia", reinicios == [1] and arq("segunda-tela") == {"ligada": True, "tenta": 0}, arq("segunda-tela"))
    reinicios.clear()
    placa(DP4=None); placa(DP4=None)
    with open(f"{VAR}/segunda-tela.json", "w") as f:
        json.dump({"ligada": False, "tenta": 0}, f)
    with open(f"{VAR}/monitores.json", "w") as f:
        json.dump({"a+b": {"principal": "a", "mons": [{"id": "b", "nome": "LG HDR WFHD"}]}}, f)
    mon.olha()
    yield 300
    pag.vai("tela")
    yield 900
    foto("um-desligado")
    v("um so: comeca direto nas opcoes, com um botao para ligar o outro", not {"Identificar", "1 · Caixinha", "Vale para todos"} & set(textos()) and {"Cor e texto", "LG HDR WFHD"} <= set(textos()), textos())
    toca("Ligar")
    yield 400
    toca("Ligar", 1)
    yield 400
    v("ligou e pediu o reinicio", reinicios == [1] and arq("segunda-tela") == {"ligada": True, "tenta": 0})
    mon.olha()
    yield 300
    v("ligado mas sem imagem: diz a verdade", any(x.startswith("Sem resposta") for x in textos()))
    foto("um-sem-resposta")
    pag.setProperty("solto", True)
    yield 500
    foto("um-solto")
    pag.setProperty("solto", False)
    # daqui em diante com o monitor ao vivo, de mentira: o que a placa responde e combinado em cada caso
    reinicios.clear()
    placa(DP4=None); placa(DP4=None)
    mon._novo = {}
    vv = Vivo()
    vv.b = None
    cx.vivo = vv
    mon._vigia()
    yield 200
    v("ao vivo quebrado: sem Procurar", not mon.segundo["vivo"] and "Procurar monitores" not in textos())
    mon._nasceu, modo_tela_espera = __import__("time").monotonic(), monitores.vivo.ESPERA
    monitores.vivo.ESPERA = 20000
    placa(DP4="TV DA SALA"); placa(DP4="TV DA SALA"); placa(DP4="TV DA SALA")
    v("nos primeiros segundos nao pergunta nada: o ao vivo ainda pode comecar", not mon.novo)
    vv.b = 1
    mon._vigia(); mon._vigia()
    yield 300
    v("o ao vivo comecou: nao pergunta, e manda olhar o cabo que ja estava", not mon.novo and not pergunta() and vv.pedidos == 1, vv.pedidos)
    monitores.vivo.ESPERA = modo_tela_espera
    v("agora tem Procurar", "Procurar monitores" in textos())
    toca("Procurar monitores")
    yield 100
    v("procurando", mon.procurando and "Procurando…" in textos() and vv.pedidos == 2)
    foto("um-procurando")
    vv.v += 1
    yield 700
    v("nada novo: diz", not mon.procurando and ditos[-1].startswith("Nenhum monitor novo") and not mon.novo, ditos[-1:])
    foto("um-procurar")
    modo_tela.segunda_liga(False)
    mon.olha()
    mon.procura(); vv.tem = {"DP4": True}; vv.v += 1
    yield 700
    v("achou com o segundo desligado: diz o nome e o botao", ditos[-1] == "Achei TV DA SALA. Toque em Ligar para usar", ditos[-1:])
    toca("Ligar")
    yield 200
    v("ligar sem pergunta e sem reiniciar", not reinicios and mon.procurando and arq("segunda-tela") == {"ligada": True, "tenta": 0} and not pergunta("Ligar o segundo"))
    vv.v += 1
    yield 700
    v("esta la e nao abriu: so ai pergunta se reinicia", pergunta() == ["Usar o monitor TV DA SALA?"] and not reinicios, pergunta())
    foto("um-ultimo-recurso")
    toca("Usar")
    yield 400
    v("aceitou: reinicia", reinicios == [1])
    # o segundo estava desligado e chegou um monitor: pergunta, e liga na hora
    reinicios.clear()
    modo_tela.segunda_liga(False)
    placa(DP4=None); placa(DP4=None); placa(DP4="OUTRO"); placa(DP4="OUTRO")
    yield 400
    v("ao vivo e desligado: pergunta sem falar em reiniciar", pergunta() == ["Usar o monitor OUTRO?"] and "Ele acabou de ser ligado." in textos(), pergunta())
    foto("um-novo-na-hora")
    toca("Usar")
    yield 300
    v("usa na hora", mon.procurando and not reinicios and arq("segunda-tela")["ligada"] is True)
    vv.v += 1; vv.tem = {}
    yield 700
    # busca, recursos especiais e o assistente
    for solto in (False, True):
        t = "solto: " if solto else "cheio: "
        pag.setProperty("solto", solto)
        pag.vai("")
        yield 600
        campo = next(x for x in itens() if x.property("dica") == "Buscar nos ajustes")
        for q, tem in (("monitor", "Procurar monitores"), ("web", "Caixinha Web"), ("computador", "Telinha e PC"), ("tamanho das coisas", "Escala"), ("ftp", "FTP"), ("terminal", "SSH"), ("escuta", "Assistente de voz")):
            campo.setProperty("texto", q)
            yield 150
            v(t + "busca " + q, tem in textos(), textos())
        campo.setProperty("texto", "zoom")
        yield 150
        foto("busca" + "-solto" * solto)
        toca("Escala")
        yield 900
        luz = [x for x in itens(pag) if x.objectName() == "l:esc" and any(c.property("opacity") > .2 and c.property("radius") == 14 and c.property("color") == j1.contentItem().childItems()[0].property("realce") for c in x.childItems())]
        v(t + "abre Tela e acende a linha", pag.property("pag") == "tela" and bool(luz))
        foto("achado" + "-solto" * solto)
        yield 2400
        pag.vai("especiais")
        yield 700
        foto("especiais" + "-solto" * solto)
        v(t + "especiais: os tres, com os enderecos", {"Telinha e PC", "Caixinha Web", "FTP", "192.0.2.10:8090", "192.0.2.10:2121"} <= set(textos()), textos())
        liga_chave("web")
        yield 400
        v(t + "desligar a Web pergunta antes", any(x.startswith("Desligar a Caixinha Web") for x in textos()) and qml("web", "e")["ligada"])
        toca("Desligar")
        yield 400
        v(t + "desligou, e o endereco sumiu", qml("web", "e")["ligada"] is False and "192.0.2.10:8090" not in textos())
        liga_chave("web")
        yield 300
        v(t + "ligar nao pergunta", qml("web", "e")["ligada"] is True)
        liga_chave("ftp")
        yield 300
        v(t + "a chave do FTP e a do Arquivos", qml("fp", "e")["ligado"] is False and "192.0.2.10:2121" not in textos())
        liga_chave("ssh")
        yield 400
        v(t + "bloquear o SSH em uso pergunta antes", "Bloquear o SSH?" in textos() and not qml("ssh", "e")["bloqueado"], textos())
        foto("ssh-pergunta" + "-solto" * solto)
        toca("Bloquear")
        yield 400
        v(t + "bloqueou", qml("ssh", "e")["bloqueado"] is True and not any(x.startswith("PC de exemplo, até") for x in textos()))
        foto("ssh-bloqueado" + "-solto" * solto)
        liga_chave("ssh")
        yield 300
        v(t + "liberar nao pergunta", qml("ssh", "e")["bloqueado"] is False)
        liga_chave("ssh")
        yield 300
        v(t + "sem ninguem usando, bloquear nao pergunta", qml("ssh", "e")["bloqueado"] is True)
        j1.findChild(QObject, "ssh").setProperty("e", {"tem": True, "bloqueado": False, "outras": False, "indo": False, "uso": [{"nome": "PC de exemplo", "ate": 0}]})
        liga_chave("ftp")
        toca("Usuário, senha e pastas")
        yield 700
        foto("ftp" + "-solto" * solto)
        v(t + "a pagina do FTP inteira", {"Acesso pela rede", "Usuário", "Pastas", "Desligar sozinho"} <= set(textos()), textos())
        pag.volta()
        yield 600
        v(t + "voltar do FTP cai em Recursos especiais", pag.property("pag") == "especiais")
        pag.vai("aparelhos")
        yield 600
        v(t + "endereco antigo aparelhos, com volta", "Link da Casa" in textos())
        pag.volta()
        yield 500
        pag.volta()
        yield 500
        toca("Assistente de voz")
        yield 700
        foto("voz" + "-solto" * solto)
        v(t + "o assistente abre dentro dos Ajustes, sem chamar o app", pag.property("pag") == "voz" and "Assistente ouvindo" in textos() and "Palavra e voz" in textos(), textos())
        toca("Microfone")
        yield 700
        v(t + "o microfone aberto por ele", "Dispositivo de entrada" in textos())
        pag.volta()
        yield 600
        v(t + "volta para ele", pag.property("pag") == "voz")
        toca("Palavra e voz")
        yield 700
        foto("palavra" + "-solto" * solto)
        v(t + "palavra e voz", pag.property("pag") == "palavra" and "Nome" in textos(), textos())
        pag.volta()
        yield 500
        pag.volta()
        yield 600
        v(t + "e a volta cai na lista", not pag.property("pag") and "Recursos especiais" in textos())
        v(t + "ninguem ficou olhando a toa", not qml("fp", "olham"), qml("fp", "olham"))
    pag.setProperty("solto", False)
    pag.setProperty("width", 1600)
    pag.vai("tela")
    yield 700
    x = {t: acha(t) for t in ("Orientação", "Tom da tela")}
    v("tela larga: duas colunas", all(x.values()) and x["Tom da tela"].mapToItem(pag, QPointF(0, 0)).x() > 800 > x["Orientação"].mapToItem(pag, QPointF(0, 0)).x())
    n = len(ditos)
    mon._procura = (vv.v, 0, 0); vv.v += 1; vv.tem = {}
    mon._procurando()
    v("acendeu: nao diz nada", len(ditos) == n and not mon.novo)
    mon.procura()
    mon._procura = (vv.v, 1, -100)
    yield 700
    v("a placa nao respondeu: diz, e para de esperar", not mon.procurando and "respondeu" in ditos[-1], ditos[-1:])


j2 = None
if CASO == "dois":
    m.loadData(OUTRA, base)
    j2 = m.rootObjects()[1]
    j2.setScreen(next(s for s in app.screens() if s.name() != app.primaryScreen().name()))
    j2.setGeometry(j2.screen().geometry())
    j2.showFullScreen()


def anda(g):
    try:
        QTimer.singleShot(next(g), lambda: anda(g))
        return
    except StopIteration:
        pass
    except Exception as e:
        v("sem erro no teste", False, repr(e))
    v("sem avisos do QML", not avisos, sorted(set(avisos))[:6])
    print("falhas:", ruim, flush=True)
    os._exit(0)      # sem desmontar: o que e de mentira some antes da pagina


QTimer.singleShot(1500, lambda: anda({"dois": dois, "um": um}[CASO]()))
app.exec()
