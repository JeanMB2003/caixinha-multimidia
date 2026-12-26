import QtQuick
import ".."
import "../widgets"
import "../widgets/Catalogo.js" as Cat
// um widget (ou icone solto) no lugar dele. Segurar levanta; segurar e soltar parado abre o menu
Item {
    id: it
    required property string uid
    required property string tipo
    required property int pag
    required property int col
    required property int lin
    required property real lw
    required property real lh
    required property bool fixo
    required property string cfgt
    required property bool livre               // fora da grade: dx, dy = quanto passou da casa dele
    required property real dx
    required property real dy
    property var pesos: null                   // divisas do grupo, enquanto o dedo arrasta
    readonly property bool marcado: ini.marcados.indexOf(uid) >= 0
    readonly property bool vaiJunto: marcado && !levado && ini.levado !== "" && ini.marcados.indexOf(ini.levado) >= 0
    readonly property real canto: { if (solto) return 26; var c = Cat.completa(tipo, JSON.parse(cfgt)); return Math.min(c.canto, height / 2) }
    readonly property bool levado: ini.levado === uid
    readonly property bool medindo: alcas.uid === uid && alcas.mexendo
    readonly property bool solto: Cat.solto(tipo)
    readonly property var pv: levado ? null : mao.previa[uid] || null      // abrindo caminho para o que esta no dedo
    readonly property real casaX: pag * ini.width + ini.mx + (pv ? pv.col : col) * ini.pw + (ini.casasW(lw) * ini.pw - lw) / 2 + (livre ? dx : 0)
    readonly property real casaY: ini.my + (pv ? pv.lin : lin) * ini.ph + (ini.casasH(lh) * ini.ph - lh) / 2 + (livre ? dy : 0)
    property bool anima: false
    Timer { running: true; interval: 60; onTriggered: it.anima = true }
    // removido: encolhe ali mesmo, ou e engolido pela lixeira onde foi solto
    property bool saindo: false; property real ix; property real iy; property real s0: 1; property real o0: 1; property real apaga: 1
    function sai(px, py) { if (saindo) return; s0 = scale; o0 = opacity; ix = x; iy = y; saindo = true; if (px !== undefined) { ax.to = px + ini.rolou - width / 2; ay.to = py - height / 2 } else { ax.to = ix; ay.to = iy } engole.start() }
    ParallelAnimation { id: engole; NumberAnimation { id: ax; target: it; property: "ix"; duration: 230; easing.type: Easing.OutCubic } NumberAnimation { id: ay; target: it; property: "iy"; duration: 230; easing.type: Easing.OutCubic } NumberAnimation { target: it; property: "apaga"; to: 0; duration: 230; easing.type: Easing.InCubic } onFinished: ini.remove1(it.uid) }
    x: saindo ? ix : levado ? mao.x0 : medindo ? alcas.rx : vaiJunto ? casaX + mao.x0 - mao.x00 : casaX
    y: saindo ? iy : levado ? mao.y0 : medindo ? alcas.ry : vaiJunto ? casaY + mao.y0 - mao.y00 : casaY
    width: medindo ? alcas.rw : lw; height: medindo ? alcas.rh : lh
    Behavior on x { enabled: it.anima && !it.saindo && !it.levado && !it.vaiJunto && !it.medindo; NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    Behavior on y { enabled: it.anima && !it.saindo && !it.levado && !it.vaiJunto && !it.medindo; NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    z: levado || saindo ? 9 : vaiJunto ? 8 : ini.sel === uid ? 5 : livre ? 2 : 1
    scale: saindo ? s0 * apaga : levado ? (mao.fora ? .5 : 1.04) : mao.lixeira === uid ? 1.18 : 1; rotation: levado && mao.andou && !solto ? -1.5 : 0; opacity: levado && mao.la ? 0 : saindo ? o0 * Math.min(1, apaga * 2) : levado && mao.fora ? .8 : 1
    Behavior on scale { enabled: !it.saindo; NumberAnimation { duration: 150; easing.type: Easing.OutCubic } } Behavior on rotation { NumberAnimation { duration: 150 } }
    readonly property bool perto: ini.organizando || Math.abs(x + width / 2 - ini.rolou - ini.width / 2) < ini.width / 2 + width / 2 - 4

    // so acorda (video, leituras) quando a pagina parou: ligar tudo no meio do movimento engasgava
    readonly property bool quer: ini.vista && perto && !ini.organizando
    property bool vivo: false
    onQuerChanged: acorda.restart()
    Component.onCompleted: acorda.restart()
    Timer { id: acorda; interval: 420; onTriggered: if (it.quer && ini.listaPg.moving) restart(); else it.vivo = it.quer }
    // em cima de uma lista que rola, a roda e so dela: no fim da lista a sobra nao troca de pagina
    MouseArea { anchors.fill: parent; onWheel: e => { e.accepted = it.tipo === "grupo" || mi.temLista(mi, it, e.x, e.y) } }      // parte vazia do widget: o toque para aqui, nao chega na pagina
    Miolo { id: mi; anchors.fill: parent; tipo: it.tipo; salvo: JSON.parse(it.cfgt); chave: it.uid; vivo: it.vivo; pesos: it.pesos; area: Qt.rect(it.casaX - it.pag * ini.width, it.casaY, it.lw, it.lh); visible: it.perto || it.levado; enabled: !ini.editando && !it.levado && !seg.passou
        grava: (k, v) => ini.mudaCfg(it.uid, k, v) }
    Rectangle { visible: it.marcado; anchors.fill: parent; anchors.margins: -5; radius: it.canto + 5; color: Qt.alpha(raiz.realce, .16); border.width: 2; border.color: raiz.realce }
    // vai receber outro widget (ou app: vira pasta)
    Rectangle { visible: mao.grupo === it.uid || (ini.agrupando !== "" && !it.solto && ini.agrupando !== it.uid); anchors.fill: parent; anchors.margins: it.solto ? -2 : -7; radius: it.canto + 7; color: "transparent"; border.width: 3; border.color: raiz.realce; opacity: mao.grupo === it.uid ? 1 : .6
        Rectangle { visible: mao.grupo === it.uid && !it.solto; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 24; width: ra.width + 40; height: 44; radius: 22; color: raiz.realce; Row { id: ra; spacing: 8; anchors.centerIn: parent; Icone { text: "library_add"; tam: 20; color: raiz.sobreRealce } Txt { text: "Soltar para agrupar"; tam: 15; font.weight: Font.Bold; color: raiz.sobreRealce } } } }

    // ---- gestos. Fora da edicao: so escuta (o toque continua sendo do widget) ate completar o tempo
    property point p0
    property bool meu: false
    // com o mouse e como no Windows: segurar parado nao abre menu (isso e do botao direito) e icone sai arrastando na hora
    property bool rato: false
    function noRaiz(p) { return raiz.mapFromItem(null, p.x, p.y) }
    function inicioToque(p, r) { p0 = p; rato = !!r; seg.passou = false; meu = true; if (rato && (solto || marcado) && !fixo) ini.presa = true      // a pagina nao pode levar o arrasto embora
        if (!rato || !solto) seg.restart() }
    function mexe(p) {
        if (!meu) return
        var dx = p.x - p0.x, dy = p.y - p0.y, longe = dx * dx + dy * dy > (rato && solto ? 36 : 160)
        if (levado) { if (longe || mao.andou) mao.leva(p.x, p.y); return }
        if (!longe) return
        if ((ini.editando || (rato && (solto || marcado))) && !fixo && !ini.agrupando) { seg.stop(); mao.pega(it, p0.x, p0.y); mao.leva(p.x, p.y) }
        else if (!seg.passou) { seg.stop(); meu = ini.editando } }
    function fim(p) {
        ini.presa = false
        if (!meu) return
        meu = false; seg.stop()
        if (levado) { var andou = mao.andou; mao.solta(); if (!andou && !ini.editando && !rato) abreMenu() }
        else if (seg.passou) { if (!rato) abreMenu() }
        else if (ini.editando && p) ini.tocouEditando(uid)
        solta.restart() }
    function desiste() { ini.presa = false; if (meu) { meu = false; seg.stop(); if (levado) mao.desiste(); solta.restart() } }
    function abreMenu() { var a = it.mapToItem(raiz, 0, 0); ini.menu(uid, a.x + width / 2, a.y, a.y + height - (solto ? 6 : 30)) }
    Timer { id: seg; property bool passou: false; interval: 450; onTriggered: { if (ini.listaPg.moving) { it.meu = false; return } passou = true; if (!it.fixo && !ini.agrupando) mao.pega(it, it.p0.x, it.p0.y) } }
    Timer { id: solta; interval: 80; onTriggered: seg.passou = false }        // o toque que levantou nao vale como clique no widget
    Item { anchors.fill: parent; z: 5
        component Escuta: PointHandler { property bool mouse: false; enabled: (!ini.editando && !ini.coberto) || active; acceptedButtons: Qt.LeftButton
            onActiveChanged: if (active) it.inicioToque(it.noRaiz(point.scenePosition), mouse); else it.fim(it.noRaiz(point.scenePosition))
            onPointChanged: if (active) it.mexe(it.noRaiz(point.scenePosition))
            onCanceled: it.desiste() }
        Escuta { id: ph; acceptedDevices: PointerDevice.TouchScreen }
        Escuta { id: pm; mouse: true; acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad }
        TapHandler { enabled: !ini.coberto; acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad; acceptedButtons: Qt.RightButton; onTapped: it.abreMenu() } }
    MouseArea { z: 6; anchors.fill: parent; enabled: ini.editando && !ph.active && !pm.active; visible: enabled; preventStealing: true
        onPressed: e => it.inicioToque(mapToItem(raiz, e.x, e.y), e.source === Qt.MouseEventNotSynthesized); onPositionChanged: e => it.mexe(mapToItem(raiz, e.x, e.y)); onReleased: e => it.fim(mapToItem(raiz, e.x, e.y)); onCanceled: it.desiste() }
    // ---- editando: tirar e fixar
    Item { z: 7; visible: ini.editando && !it.levado && !it.medindo && !ini.agrupando && ini.sel !== it.uid; anchors.fill: parent
        Selo { visible: !it.fixo; x: -14; y: -14; icone: "remove"; fundo: "white"; tinta: "#7A1230"; onTocou: ini.remove(it.uid) }
        Selo { anchors.right: parent.right; anchors.rightMargin: -14; y: -14; icone: "push_pin"; fundo: it.fixo ? raiz.realce : "#D0200C16"; tinta: it.fixo ? raiz.sobreRealce : "white"; onTocou: ini.poe(it.uid, { fixo: !it.fixo }) } }
}
