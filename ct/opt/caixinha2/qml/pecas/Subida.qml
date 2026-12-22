import QtQuick
import ".."
// painel que sobe por cima de uma pagina dos Ajustes (solto ou tela cheia). Sempre do mesmo tamanho; justa: do tamanho do que tem dentro
Item { id: su; property bool aberta: false; property string titulo; property bool volta: false; property bool justa: false; default property alias dentro: ro.dentro; property alias rolo: ro; signal voltou()
    parent: a; anchors.fill: parent; z: 5; readonly property int margem: a.solto ? 8 : 12
    property real k: aberta ? 1 : 0; Behavior on k { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    visible: k > 0; onAbertaChanged: ro.contentY = 0
    Rectangle { anchors.fill: parent; radius: a.solto ? 28 : 0; color: "black"; opacity: su.k * .5 }
    MouseArea { anchors.fill: parent; enabled: su.aberta; acceptedButtons: Qt.AllButtons; onClicked: su.aberta = false; onWheel: {} }
    Item { anchors.fill: parent; clip: true
        Rectangle { x: (parent.width - width) / 2; width: Math.min(640, parent.width - 2 * su.margem); height: Math.min(su.justa ? ro.coluna.height + 100 : 660, parent.height - 2 * su.margem - (a.solto ? 0 : 60)); y: parent.height - (height + su.margem) * su.k; radius: 24; color: Qt.alpha(raiz.painel, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
            MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
            Redondo { id: vt; visible: su.volta; x: 14; y: 13; icone: "arrow_back"; tam: 40; onTocou: su.voltou() }
            Txt { x: su.volta ? 66 : 20; y: 13; height: 40; verticalAlignment: Text.AlignVCenter; text: su.titulo; tam: 20; font.weight: Font.DemiBold }
            Redondo { anchors.right: parent.right; anchors.rightMargin: 14; y: 13; icone: "close"; tam: 40; onTocou: su.aberta = false }
            Rola { id: ro; x: 16; y: 66; width: parent.width - 32; height: parent.height - 78 } } } }
