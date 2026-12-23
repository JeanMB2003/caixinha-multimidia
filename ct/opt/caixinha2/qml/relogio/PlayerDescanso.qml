import QtQuick
import ".."
import "../barras"
// player pequeno no pe do descanso (so com a tela acesa). Tocar nele nao tira do descanso
Rectangle { id: p; property bool aberto: false; property color cor: "white"
    height: 96; radius: 30; color: Qt.alpha(cor, .12); opacity: aberto ? 1 : 0; visible: opacity > 0; enabled: aberto; Behavior on opacity { NumberAnimation { duration: 320 } }
    readonly property real dur: cx.faixa.dur || 0
    component B: Rectangle { id: b; property string icone; property bool forte: false; signal tocou(); width: forte ? 58 : 48; height: width; radius: width / 2; color: forte ? p.cor : Qt.alpha(p.cor, m.pressed ? .26 : .12); scale: m.pressed ? .92 : 1; Behavior on scale { NumberAnimation { duration: 110 } } anchors.verticalCenter: parent.verticalCenter
        Icone { anchors.centerIn: parent; text: b.icone; tam: b.width * .54; color: b.forte ? (p.cor.r > .5 ? "#1C1B1F" : "white") : p.cor } MouseArea { id: m; anchors.fill: parent; anchors.margins: -4; onClicked: { descansa.mexeu(); b.tocou() } } }
    MouseArea { anchors.fill: parent; onClicked: descansa.mexeu() }
    Capinha { id: ca; x: 14; width: 68; height: 68; radius: 18; anchors.verticalCenter: parent.verticalCenter }
    Column { x: 98; width: bs.x - x - 16; anchors.verticalCenter: parent.verticalCenter; spacing: 1
        Txt { width: parent.width; text: cx.faixa.titulo || ""; tam: 18; font.weight: Font.DemiBold; color: p.cor } Txt { width: parent.width; text: cx.faixa.artista || ""; tam: 14.5; color: p.cor; opacity: .75 }
        Item { width: parent.width; height: 14; visible: p.dur > 0; Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 4; radius: 2; color: Qt.alpha(p.cor, .2); Rectangle { height: 4; radius: 2; color: p.cor; width: parent.width * Math.min(1, (cx.faixa.pos || 0) / Math.max(1, p.dur)); Behavior on width { NumberAnimation { duration: 900 } } } } } }
    Row { id: bs; anchors.right: parent.right; anchors.rightMargin: 16; height: parent.height; spacing: 10
        B { icone: "skip_previous"; onTocou: cx.musica("Previous") } B { forte: true; icone: cx.faixa.tocando ? "pause" : "play_arrow"; onTocou: cx.musica("PlayPause") } B { icone: "skip_next"; onTocou: cx.musica("Next") } } }
