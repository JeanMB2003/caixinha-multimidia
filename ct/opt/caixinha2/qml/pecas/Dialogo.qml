import QtQuick
import ".."
// caixa por cima da pagina: sempre no alto, para o teclado nao cobrir; o que nao cabe rola
Item { id: d; anchors.fill: parent; z: 20; property bool aberto: false; property string titulo; property real larg: 520; property real raio: 0      // raio: canto da pagina que ele escurece
    default property alias dentro: r.dentro; property alias pe: rod.data
    visible: opacity > 0; opacity: aberto ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 150 } }
    Rectangle { anchors.fill: parent; radius: d.raio; color: "black"; opacity: .5 } MouseArea { anchors.fill: parent; onClicked: d.aberto = false; onWheel: {} }
    Rectangle { width: Math.min(d.larg, d.width - 24); height: Math.min(r.coluna.height + 66 + 78, d.height - 24); anchors.horizontalCenter: parent.horizontalCenter; y: Math.max(12, Math.min(90, (d.height - height) / 2)); radius: 28; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .18)
        MouseArea { anchors.fill: parent; onWheel: {} }
        Txt { x: 22; y: 18; text: d.titulo; tam: 20; font.weight: Font.DemiBold } Redondo { icone: "close"; tam: 42; anchors.right: parent.right; anchors.rightMargin: 14; y: 12; onTocou: d.aberto = false }
        Rola { id: r; x: 22; y: 66; width: parent.width - 44; height: parent.height - 66 - 74; clip: true; folga: 0 }
        Row { id: rod; anchors.right: parent.right; anchors.rightMargin: 22; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; spacing: 10 } } }
