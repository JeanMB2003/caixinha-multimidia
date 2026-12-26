import QtQuick
import ".."
import "../widgets" as W
// um app aberto: a ultima imagem dele em cima, icone e nome embaixo
Item { id: c
    property string ident
    property int uid
    readonly property var janela: { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.uid === uid) return w } return null }
    // onde a imagem dele esta desenhada agora. Um monitor nao desenha direto o que e do outro: nesse caso vai uma foto
    readonly property Item ca: janela ? janela.mioloEm(raiz) : null
    readonly property Item fonte: ca || (janela ? janela.mioloMora : null)
    readonly property bool mesmo: !!ca
    // uma pagina da caixinha guardada nao tem imagem enquanto ninguem olha: acorda, espera ela se desenhar e volta a dormir
    property var acordada: null
    function dorme() { if (acordada) acordada.olhos--; acordada = null }
    Timer { id: espera; interval: 300; onTriggered: { c.tira(); dorme1.restart() } }
    Timer { id: dorme1; interval: 300; onTriggered: c.dorme() }
    Component.onDestruction: dorme()
    function olha() { if (!janela || typeof escolhe === "undefined" || !escolhe || !escolhe.vazia) return; tira(); if (janela.interno && !acordada) { acordada = janela; janela.olhos++; espera.restart() } }
    function tira() { if (!fonte || typeof escolhe === "undefined" || !escolhe || !escolhe.vazia) return; if (mesmo) im.scheduleUpdate(); else if (fonte.width > 0 && fonte.height > 0) fonte.grabToImage(r => { retrato.source = r.url }, Qt.size(420, Math.round(420 * fonte.height / fonte.width))) }
    onFonteChanged: Qt.callLater(olha)
    Connections { target: escolhe; function onVaziaChanged() { c.olha() } }
    Component.onCompleted: Qt.callLater(olha)
    signal tocou()
    width: 210; height: 180; scale: m.pressed ? .96 : 1; Behavior on scale { NumberAnimation { duration: 120 } }
    W.Recorte { anchors.fill: parent; raio: 22
        Rectangle { anchors.fill: parent; color: raiz.painel }
        Bolinha { visible: c.mesmo || retrato.status !== Image.Ready; ident: c.ident; tam: 64; anchors.horizontalCenter: parent.horizontalCenter; y: 33; opacity: .5 }      // ate a imagem chegar
        ShaderEffectSource { id: im; visible: c.mesmo; width: 210; height: 130; live: false; smooth: true; mipmap: true; sourceItem: c.mesmo ? c.fonte : null
            sourceRect: c.fonte ? Qt.rect(0, 0, c.fonte.width, c.fonte.width * 130 / 210) : Qt.rect(0, 0, 0, 0); textureSize: Qt.size(420, 260) }
        Item { visible: !c.mesmo; width: 210; height: 130; clip: true; Image { id: retrato; width: 210; height: c.fonte && c.fonte.width > 0 ? 210 * c.fonte.height / c.fonte.width : 130; smooth: true } }      // a foto so vale enquanto esta aqui: o Qt a joga fora logo depois de entregar
        Rectangle { y: 130; width: 210; height: 50; color: Qt.rgba(1, 1, 1, .1) } }
    Bolinha { id: bo; ident: c.ident; tam: 32; x: 10; y: 139 }
    Txt { x: 52; y: 130; height: 50; width: 148; verticalAlignment: Text.AlignVCenter; tam: 15; font.weight: Font.DemiBold; text: raiz.app(c.ident) ? raiz.app(c.ident).nome : "" }
    MouseArea { id: m; anchors.fill: parent; onClicked: { abertura.nasce(c.ident, bo, "inicio"); c.tocou() } }
}
