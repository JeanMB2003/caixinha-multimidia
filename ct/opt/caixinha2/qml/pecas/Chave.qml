import QtQuick
// liga/desliga. Mostra na hora o que foi pedido e volta sozinha se nao aconteceu
Rectangle { id: c
    property bool valor: false
    property int pediu: -1
    readonly property bool v: pediu >= 0 ? pediu === 1 : valor
    signal mudou(bool v)
    onValorChanged: pediu = -1
    anchors.verticalCenter: parent ? parent.verticalCenter : undefined
    width: 50; height: 28; radius: 14; opacity: enabled ? 1 : .4; color: v ? raiz.realce : Qt.rgba(1, 1, 1, .3); Behavior on color { ColorAnimation { duration: 140 } }
    Rectangle { width: 22; height: 22; radius: 11; y: 3; x: c.v ? 25 : 3; color: c.v ? raiz.sobreRealce : "white"; Behavior on x { NumberAnimation { duration: 140 } } }
    Timer { id: volta; interval: 9000; onTriggered: c.pediu = -1 }
    MouseArea { anchors.fill: parent; anchors.margins: -10; onClicked: { var n = !c.v; c.pediu = n ? 1 : 0; volta.restart(); c.mudou(n) } }
}
