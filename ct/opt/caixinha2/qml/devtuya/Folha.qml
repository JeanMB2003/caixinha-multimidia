import QtQuick
import ".."
import "../pecas"
// painel que sobe por cima da tela, do tamanho do que tem dentro. Com o teclado aberto ele vai para o alto
Item { id: f; property bool aberta: false; property string titulo; default property alias dentro: ro.dentro
    parent: dv.palco; anchors.fill: parent; z: 10; visible: k > 0
    property real k: aberta ? 1 : 0; Behavior on k { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    onAbertaChanged: { ro.contentY = 0; if (!aberta) raiz.teclado = false }
    readonly property real fundo: raiz.teclado && parent ? Math.min(height, Math.max(240, parent.mapFromItem(raiz, 0, raiz.pe).y - 8)) : height
    Rectangle { anchors.fill: parent; color: "black"; opacity: f.k * .5 }
    MouseArea { anchors.fill: parent; enabled: f.aberta; onClicked: f.aberta = false; onWheel: {} }
    Item { anchors.fill: parent; clip: true
        Rectangle { x: 12; width: parent.width - 24; height: Math.min(ro.coluna.height + 96, f.fundo - 24); y: f.fundo - 12 - height + (1 - f.k) * (height + 40); radius: 24; color: Qt.alpha(raiz.painel, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
            Behavior on y { enabled: f.k === 1; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            MouseArea { anchors.fill: parent; onWheel: {} }
            Txt { x: 20; y: 13; width: parent.width - 90; height: 40; verticalAlignment: Text.AlignVCenter; text: f.titulo; tam: 20; font.weight: Font.DemiBold }
            Redondo { anchors.right: parent.right; anchors.rightMargin: 14; y: 13; icone: "close"; tam: 40; onTocou: f.aberta = false }
            Rola { id: ro; x: 16; y: 64; width: parent.width - 32; height: parent.height - 78; folga: 4 } } } }
