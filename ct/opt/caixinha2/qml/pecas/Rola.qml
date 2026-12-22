import QtQuick
// coluna que rola, com o fiozinho do lado. O corte fica 12 para fora: botao no canto e barra crescida nao saem cortados
Item { id: f; default property alias dentro: c.data; property alias coluna: c; property real folga: 14; property alias contentY: fl.contentY
    readonly property int respiro: 12
    readonly property bool rola: c.height + folga > height
    Flickable { id: fl; x: -f.respiro; y: -f.respiro; width: f.width + 2 * f.respiro; height: f.height + 2 * f.respiro; clip: true; boundsBehavior: Flickable.StopAtBounds; interactive: f.rola
        contentHeight: f.rola ? c.height + f.folga + 2 * f.respiro : height
        Column { id: c; x: f.respiro; y: f.respiro; width: f.width; spacing: 12 } }
    Rectangle { visible: f.rola; opacity: fl.moving ? .7 : .25; Behavior on opacity { NumberAnimation { duration: 250 } } x: f.width + 5; width: 4; radius: 2; color: "white"
        height: Math.max(40, f.height * f.height / (c.height + f.folga)); y: fl.contentY / Math.max(1, fl.contentHeight - fl.height) * (f.height - height) } }
