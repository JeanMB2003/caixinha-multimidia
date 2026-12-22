import QtQuick
import "Catalogo.js" as Cat
// varios widgets no mesmo lugar: passa com o dedo, sozinho, ou na hora certa
Item { id: p; Cartaz {}      // o cartao e do grupo e fica parado: so o conteudo passa
    readonly property bool cima: w.estilo === "cima"
    readonly property var ms: w.cfg.membros || []
    readonly property bool mini: width < 230 || height < 190      // grupo pequeno: menos margem, para sobrar widget
    property double pausa: 0
    function mexeu() { if (w.cfg.pausa) pausa = Date.now() + 20000 }
    function vaiPara(tipo) { for (var i = 0; i < ms.length; i++) if (Cat.folhas([ms[i]]).some(m => m.tipo === tipo)) { lv.currentIndex = i; if (ms[i].tipo === "grupo") { la.tipo = tipo; la.restart() } pausa = Math.max(pausa, Date.now() + 15000); return } }
    // grupo de dentro, na pagina que esta a vista
    function deDentro() { var g = lv.currentItem ? lv.currentItem.miolo.item : null; return g && g.roda ? g : null }
    Timer { id: la; property string tipo; interval: 450; onTriggered: { var g = p.deDentro(); if (g) g.vaiPara(tipo) } }
    property double ate: 0
    function roda(d) { mexeu(); if (!d || Date.now() < ate) return; ate = Date.now() + 280; lv.currentIndex = Math.max(0, Math.min(lv.count - 1, lv.currentIndex + (d < 0 ? 1 : -1))) }
    readonly property bool tocando: !!cx.faixa.tocando
    onTocandoChanged: if (tocando && w.vivo && w.cfg.certa && Date.now() >= pausa) vaiPara("musica")
    readonly property string alguem: { if (!w.cfg.certa) return ""; var a = wd.alertas.find(x => x.agora); return a ? a.id : "" }
    onAlguemChanged: if (alguem && w.vivo && Date.now() >= pausa) vaiPara("camera")
    Le { de: "alertas"; cada: 4000; running: w.vivo && !!w.cfg.certa && Cat.folhas(p.ms).some(m => m.tipo === "camera") }
    // so quem mudou e refeito: a lista guarda texto
    ListView { id: lv; anchors.fill: parent; clip: true; orientation: p.cima ? ListView.Vertical : ListView.Horizontal; spacing: 10
        snapMode: ListView.SnapOneItem; highlightRangeMode: width > 1 && height > 1 ? ListView.StrictlyEnforceRange : ListView.NoHighlightRange; highlightMoveDuration: 320; boundsBehavior: Flickable.StopAtBounds
        cacheBuffer: 0; model: p.ms.length; onMovementStarted: p.mexeu()
        delegate: Item { id: pag; required property int index; width: lv.width; height: lv.height; readonly property bool atual: ListView.isCurrentItem; readonly property alias miolo: mi
          MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton; onWheel: {} }      // fim da lista de dentro: nao passa de widget sem querer
          Miolo { id: mi; readonly property int index: pag.index; readonly property var m: p.ms[index] || ({ tipo: "", cfg: {} }); readonly property bool cheio: Cat.enche(m.tipo)
            nu: true; contra: p.cima ? "lado" : "cima"; fimDaVolta: () => pag.atual && p.passaSozinho(); pretoDeFora: w.preto || w.claro; raio: w.cfg.canto; readonly property int bx: p.mini ? 6 : 16; readonly property int by: p.mini ? 6 : 14; x: cheio ? 0 : bx; y: cheio ? 0 : by; width: pag.width - (cheio ? 0 : p.cima ? bx + (p.mini ? 22 : 30) : 2 * bx); height: pag.height - (cheio ? 0 : p.cima || p.ms.length < 2 ? 2 * by : by + (p.mini ? 20 : 36)); tipo: m.tipo; salvo: m.cfg; chave: m.uid || ""; amostra: w.amostra
            vivo: w.vivo && (pag.atual || lv.moving); grava: (k, v) => w.muda("membros", p.ms.map((x, i) => i === index ? Object.assign({}, x, { cfg: Object.assign({}, x.cfg, { [k]: v }) }) : x)) } } }
    // roda do mouse: mexe no que esta embaixo dela. Lista rola; grupo de dentro passa no sentido dele; na beirada das bolinhas (ou com Shift), passa o de fora
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton
        onWheel: e => { p.mexeu(); var beira = p.cima ? e.x > p.width - 34 : e.y > p.height - 40, x = e.angleDelta.x || (e.modifiers & Qt.ShiftModifier ? e.angleDelta.y : 0), g = beira || x ? null : p.deDentro()
            if (!beira && !x && w.temLista(g ? g.naFrente() : lv.currentItem, p, e.x, e.y)) { e.accepted = false; return }
            if (g) g.roda(e.angleDelta.y); else p.roda(x || e.angleDelta.y) } }
    function naFrente() { return lv.currentItem }
    PointHandler { onActiveChanged: if (active) p.mexeu() }
    // sozinho: a pagina que tem outro grupo (ou cameras alternando) so sai depois de mostrar todos os de dentro
    readonly property bool gira: w.cfg.auto > 0 && ms.length > 1
    function passaSozinho() { if (!gira || !w.vivo || lv.moving || Date.now() < pausa) return false; lv.currentIndex = (lv.currentIndex + 1) % ms.length; return true }
    Connections { target: lv; function onCurrentIndexChanged() { if (tq.running) tq.restart() } }
    Timer { id: tq; interval: (w.cfg.auto || 8) * 1000; repeat: true; running: w.vivo && p.gira
        onTriggered: { var g = p.deDentro(); if (g && g.gira) return; if (lv.currentIndex === lv.count - 1 && w.fimDaVolta && Date.now() >= p.pausa && w.fimDaVolta()) return; p.passaSozinho() } }
    Rectangle { visible: p.ms.length > 1; color: p.mini ? "transparent" : "#C8140C12"; radius: 10; width: (p.cima ? 19 : pn.width + 18); height: p.cima ? pn.height + 18 : 19
        x: p.cima ? p.width - width - (p.mini ? 1 : 10) : (p.width - width) / 2; y: p.cima ? (p.height - height) / 2 : p.height - height - (p.mini ? 0 : 10)
        Grid { id: pn; anchors.centerIn: parent; columns: p.cima ? 1 : 99; spacing: 6; Repeater { model: p.ms.length; Rectangle { required property int index; readonly property bool on: lv.currentIndex === index; width: on && !p.cima ? 18 : 7; height: on && p.cima ? 18 : 7; radius: 4; color: on ? raiz.realce : "#C9B3BB"; Behavior on width { NumberAnimation { duration: 180 } } Behavior on height { NumberAnimation { duration: 180 } } } } } } }
