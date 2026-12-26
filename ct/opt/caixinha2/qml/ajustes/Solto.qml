import QtQuick
import "../vivo" as Vv
import "../abrir"
import ".."
// os Ajustes por cima do app: exatamente o quadro da central, sempre do mesmo tamanho.
// Entre a central e os Ajustes o painel nao se mexe: o conteudo de um se apaga e, com o quadro vazio, o do outro entra. Nunca os dois ao mesmo tempo
Item { id: s; anchors.fill: parent; property bool aberto: false; property bool vista: false; property string pend; property alias conteudo: l.item
    property string entrada: ""      // a pagina pedida pela central: voltar dela cai na central, e nao na lista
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
    // o painel carrega a imagem da tela cheia: ela e montada (fora da vista) antes de ele crescer, entao nunca cresce vazio
    property var jan: null; property Item cheio: null      // a janela dos Ajustes e o conteudo dela (Cheio.qml se apresenta)
    function encolhe(p, r) { entrada = ""; anima.stop(); monta.stop(); jan = raiz.janelaDe("ajustes"); de = r; subindo = false; passa = true; t = 0; if (l.item) l.item.vai(p); else pend = p || ""; aberto = true; olha() }
    function cresce() { if (passa) return; de = { x: 0, y: 0, w: raiz.width, h: raiz.areaH }; subindo = true; passa = true
        if (cheio) cheio.vai(l.item.pag); else raiz.ajustesPag = l.item.pag
        if (!raiz.uidDe("ajustes")) raiz.nova("ajustes", true, null)
        monta.n = 0; monta.restart() }
    Timer { id: monta; property int n: 0; interval: 30; repeat: true; onTriggered: { n++
        if (!s.jan) { s.jan = raiz.janelaDe("ajustes"); if (s.jan) s.jan.prepara(raiz.width, raiz.areaH); if (n < 40) return }      // volta depois: a imagem precisa de um quadro para existir
        if (n < 40 && !(s.cheio && s.cheio.pronta && s.cheio.pag === l.item.pag)) return
        stop(); anima.to = 0; anima.restart() } }
    function chegou() { if (passa && subindo && t === 0) aberto = false }      // a tela cheia ja esta embaixo
    NumberAnimation { id: anima; target: s; property: "t"; duration: 340; easing.type: Easing.InOutCubic
        onFinished: if (!s.subindo) { s.passa = false; s.jan = null } else { raiz.poe(raiz.uidDe("ajustes") || raiz.nova("ajustes", true, null), "cheia"); garante.restart() } }
    Timer { id: garante; interval: 900; onTriggered: s.chegou() }
    function abre(qual) {      // nao chamar de "p": e o andamento da troca, e zerar ele apagava a pagina pedida
        entrada = raiz.central && qual ? qual : ""
        if (raiz.central) { espera.restart(); p = 0; troca = "ida"; raiz.central = false }
        if (l.item) { l.item.le(); l.item.vai(qual) } else pend = qual || ""
        aberto = true; olha() }
    function olha() { if (!aberto || !pronta || vista) return; vista = true; if (troca === "ida") passaP.restart(); if (passa && !subindo) { var u = raiz.uidDe("ajustes"); if (raiz.ehSolta(u)) raiz.minimiza(u); else raiz.tiraDaTela(u); anima.to = 1; anima.restart() } }          // so aparece com a pagina montada
    function paraCentral() { p = 0; troca = "volta"; espera.restart(); raiz.central = true; aberto = false; passaP.restart() }
    onProntaChanged: olha()
    onAbertoChanged: if (!aberto) { anima.stop(); monta.stop(); vista = false; passa = false; jan = null; if (troca === "ida") troca = "" }
    onVisibleChanged: if (!visible) { t = 1; entrada = ""; if (l.item) l.item.zera() }      // fica montado para abrir na hora; fechado, volta para o comeco e tranca
    Timer { id: espera; interval: 4000; onTriggered: s.troca = "" }
    // abre: sai do canto, perto do relogio; fecha: recolhe para la. Fica opaco quase o caminho todo: apagando parado, o que esta atras aparecia no meio do texto
    property real v: (troca ? meuQuadro && (vista || troca === "volta") : vista) && !descansa.aberto ? 1 : 0; Behavior on v { enabled: !s.passa && !s.troca; NumberAnimation { duration: 190; easing.type: s.aberto ? Easing.OutCubic : Easing.InQuad } }
    visible: opacity > 0; opacity: Math.min(1, v * 9)
    Rectangle { anchors.fill: parent; color: "black"; opacity: .32 * s.t * s.v; visible: !s.troca }       // na troca quem escurece o fundo e a central
    MouseArea { anchors.fill: parent; enabled: s.aberto; acceptedButtons: Qt.AllButtons; onPressed: s.aberto = false; onWheel: {} }
    // abrindo e fechando ele e uma folha so (sem isso cada peca fica transparente sozinha)
    Rectangle { id: cx1; layer.enabled: s.v < 1 && s.v > 0; layer.smooth: true; layer.textureSize: Qt.size(Math.round(width * 1.5), Math.round(height * 1.5)); transformOrigin: Item.BottomRight; scale: .1 + .9 * s.v
        readonly property real fw: centralItem.larg; readonly property real fh: centralItem.alt; readonly property real fx: raiz.width - fw - 12; readonly property real fy: raiz.pe - 8 - fh
        function m(a, b) { return a + (b - a) * s.t }
        x: m(s.de.x, fx); y: m(s.de.y, fy); width: m(s.de.w, fw); height: m(s.de.h, fh); radius: 28 * s.t; clip: s.t < 1; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Vv.Vidro { anchors.fill: parent; anchors.margins: s.t; raio: 27 * s.t; cheio: 0 }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
        // um conteudo sai, o outro entra: nunca os dois textos juntos
        ImagemApp { enche: true; visible: !!s.jan; janela: s.jan; viva: true; acorda: s.passa; width: cx1.width; height: cx1.height; raio: cx1.radius; opacity: Math.max(0, Math.min(1, (.82 - s.t) / .27)) }
        Loader { id: l; layer.enabled: opacity < 1 && opacity > 0; layer.smooth: true; layer.textureSize: Qt.size(Math.round(width * 1.5), Math.round(height * 1.5)); width: cx1.fw; height: cx1.fh; transformOrigin: Item.TopLeft; scale: cx1.width / cx1.fw; opacity: (s.passa ? Math.max(0, (s.t - .8) / .2) : 1) * s.aqui; x: s.troca === "ida" ? 26 * (1 - s.entra) : 0; active: true; asynchronous: true; onLoaded: if (s.aberto) { item.le(); item.vai(s.pend); s.olha() }
            sourceComponent: Ajustes { solto: true; entrada: s.entrada; onFechou: s.aberto = false; onParaCentral: s.paraCentral(); onMuda: s.cresce() } } } }
