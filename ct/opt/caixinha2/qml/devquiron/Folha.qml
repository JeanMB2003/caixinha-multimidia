import QtQuick
import ".."
import "../pecas"
// painel que sobe por cima da tela, do tamanho do que tem dentro. Com o teclado aberto ele fica em cima dele; os botoes nao rolam
Item { id: f; property bool aberta: false; property string titulo; default property alias dentro: ro.dentro; property alias pe: rod.data
    anchors.fill: parent; z: 10; visible: k > 0; property real k: aberta ? 1 : 0; Behavior on k { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    Rectangle { anchors.fill: parent; color: "black"; opacity: f.k * .5 }
    MouseArea { anchors.fill: parent; enabled: f.aberta; onClicked: f.aberta = false; onWheel: {} }
    Item { anchors.fill: parent; clip: true
        Rectangle { width: Math.min(700, parent.width - 24); anchors.horizontalCenter: parent.horizontalCenter; height: Math.min(ro.coluna.height + 148, pq.limite - 16); y: pq.limite - 12 - height + (1 - f.k) * (height + 40); radius: 24; color: Qt.alpha(raiz.painel, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
            MouseArea { anchors.fill: parent; onWheel: {} }
            Txt { x: 20; y: 13; width: parent.width - 90; height: 40; verticalAlignment: Text.AlignVCenter; text: f.titulo; tam: 20; font.weight: Font.DemiBold }
            Redondo { anchors.right: parent.right; anchors.rightMargin: 14; y: 13; icone: "close"; tam: 40; onTocou: f.aberta = false }
            Rola { id: ro; x: 18; y: 64; width: parent.width - 36; height: parent.height - 64 - 80; folga: 0 }
            Row { id: rod; x: 18; y: parent.height - 64; width: parent.width - 36; spacing: 10 } } } }
