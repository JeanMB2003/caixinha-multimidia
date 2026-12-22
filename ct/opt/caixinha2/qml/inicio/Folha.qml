import QtQuick
import ".."
// folha que sobe de baixo (em pe) ou entra pela direita (deitada)
Item { id: f; anchors.fill: parent; property bool aberta: false; property real topo: 110; default property alias dentro: cor.data; readonly property alias corpo: cor; signal fechou()
    readonly property bool lado: width > height
    property real a: aberta ? 1 : 0; Behavior on a { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
    visible: a > 0; onAbertaChanged: if (!aberta) fechou()
    Rectangle { anchors.fill: parent; color: "black"; opacity: f.a * .45 } MouseArea { anchors.fill: parent; enabled: f.aberta; onClicked: f.aberta = false; onWheel: {} }
    Rectangle { id: cor; radius: 32; color: Qt.alpha(raiz.painel, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .1); clip: true
        width: f.lado ? Math.min(700, f.width * .56) : f.width; height: f.lado ? f.height + 32 : f.height - f.topo + 32; x: f.lado ? f.width - width * f.a : 0; y: f.lado ? 0 : f.height - (height - 32) * f.a
        MouseArea { anchors.fill: parent; onWheel: {} } Rectangle { width: 48; height: 5; radius: 3; color: "white"; opacity: .4; anchors.horizontalCenter: parent.horizontalCenter; y: 12 } } }
