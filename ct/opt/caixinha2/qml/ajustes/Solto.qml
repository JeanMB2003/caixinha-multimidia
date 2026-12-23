import QtQuick
import "../vivo" as Vv
import ".."
// os Ajustes por cima do app: exatamente o quadro da central, sempre do mesmo tamanho.
// Entre a central e os Ajustes o painel nao se mexe: o conteudo de um se apaga e, com o quadro vazio, o do outro entra. Nunca os dois ao mesmo tempo
Item { id: s; anchors.fill: parent; property bool aberto: false; property bool vista: false; property string pend; property alias conteudo: l.item
    property string troca: ""        // "ida" = veio da central; "volta" = voltando para ela
    property real p: 1               // o andamento da troca
    readonly property bool virou: p >= .32      // daqui em diante o quadro e o de quem chega
    readonly property real sai: Math.max(0, 1 - p / .32)
    readonly property real entra: Math.max(0, (p - .32) / .68)
    readonly property bool meuQuadro: troca === "ida" ? virou : troca === "volta" ? !virou : true
    readonly property real aqui: troca === "ida" ? entra : troca === "volta" ? sai : 1       // quanto se ve do conteudo daqui e do de la
    readonly property real la: troca === "ida" ? sai : troca === "volta" ? entra : 1
    NumberAnimation { id: passaP; target: s; property: "p"; from: 0; to: 1; duration: 330; easing.type: Easing.OutSine; onFinished: s.troca = "" }
    readonly property bool pronta: !!l.item && l.item.pronta
    // tela cheia <-> flutuante: o proprio painel encolhe ate o lugar dele (t 0 = no tamanho da tela, 1 = no lugar)
    property bool passa: false
    property bool subindo: false
    property real t: 1
    property var de: ({ x: 0, y: 0, w: 720, h: 1280 })
    function encolhe(p, r) { anima.stop(); de = r; subindo = false; passa = true; t = 0; if (l.item) l.item.vai(p); else pend = p || ""; aberto = true; olha() }
    function cresce() { raiz.ajustesPag = l.item.pag; de = { x: 0, y: 0, w: raiz.width, h: raiz.areaH }; subindo = true; passa = true; anima.to = 0; anima.restart() }
    function chegou() { if (passa && subindo && t === 0) { passa = false; aberto = false } }      // a tela cheia ja esta embaixo
    NumberAnimation { id: anima; target: s; property: "t"; duration: 300; easing.type: Easing.OutCubic
        onFinished: if (!s.subindo) s.passa = false; else { raiz.poe(raiz.uidDe("ajustes") || raiz.nova("ajustes", true, null), "cheia"); garante.restart() } }
    Timer { id: garante; interval: 900; onTriggered: s.chegou() }
    function abre(p) {
        if (raiz.central) { espera.restart(); p = 0; troca = "ida"; raiz.central = false }
        if (l.item) { l.item.le(); l.item.vai(p) } else pend = p || ""
        aberto = true; olha() }
    function olha() { if (!aberto || !pronta || vista) return; vista = true; if (troca === "ida") passaP.restart(); if (passa && !subindo) { var u = raiz.uidDe("ajustes"); if (raiz.ehSolta(u)) raiz.minimiza(u); else raiz.tiraDaTela(u); anima.to = 1; anima.restart() } }          // so aparece com a pagina montada
    function paraCentral() { p = 0; troca = "volta"; espera.restart(); raiz.central = true; aberto = false; passaP.restart() }
    onProntaChanged: olha()
    onAbertoChanged: if (!aberto) { anima.stop(); passa = false; vista = false; if (troca === "ida") troca = "" }
    onVisibleChanged: if (!visible) { t = 1; if (l.item) l.item.zera() }      // fica montado para abrir na hora; fechado, volta para o comeco e tranca
    Timer { id: espera; interval: 4000; onTriggered: s.troca = "" }
    visible: opacity > 0; opacity: (troca ? meuQuadro && (vista || troca === "volta") : vista) && !descansa.aberto ? 1 : 0; Behavior on opacity { enabled: !s.passa && !s.troca; NumberAnimation { duration: 150 } }
    Rectangle { anchors.fill: parent; color: "black"; opacity: .32 * s.t; visible: !s.troca }       // na troca quem escurece o fundo e a central
    MouseArea { anchors.fill: parent; enabled: s.aberto; acceptedButtons: Qt.AllButtons; onPressed: s.aberto = false; onWheel: {} }
    Rectangle { id: cx1; readonly property real fw: centralItem.larg; readonly property real fh: centralItem.alt; readonly property real fx: raiz.width - fw - 12; readonly property real fy: raiz.pe - 8 - fh
        function m(a, b) { return a + (b - a) * s.t }
        x: m(s.de.x, fx); y: m(s.de.y, fy); width: m(s.de.w, fw); height: m(s.de.h, fh); radius: 28 * s.t; clip: s.t < 1; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Vv.Vidro { anchors.fill: parent; anchors.margins: s.t; raio: 27 * s.t; cheio: 0 }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
        Loader { id: l; width: cx1.fw; height: cx1.fh; transformOrigin: Item.TopLeft; scale: cx1.width / cx1.fw; opacity: Math.min(1, s.t * 1.6) * s.aqui; x: s.troca === "ida" ? 26 * (1 - s.entra) : 0; active: true; asynchronous: true; onLoaded: if (s.aberto) { item.le(); item.vai(s.pend); s.olha() }
            sourceComponent: Ajustes { solto: true; onFechou: s.aberto = false; onParaCentral: s.paraCentral(); onMuda: s.cresce() } } } }
