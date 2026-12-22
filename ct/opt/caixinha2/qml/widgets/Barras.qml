import QtQuick
// nome, barra e valor, um embaixo do outro
Column { id: c; property var itens: []; property real nome: 60; property real valor: 50; property real lh: 30
    Repeater { model: c.itens.length; Item { id: i; required property int index; readonly property var q: c.itens[index]; width: c.width; height: c.lh
        WTxt { text: i.q.n; t: 14; font.weight: Font.DemiBold; width: c.nome; anchors.verticalCenter: parent.verticalCenter }
        Rectangle { x: c.nome + 8; width: Math.max(10, c.width - c.nome - c.valor - 20); height: 8; radius: 4; color: Qt.alpha(w.tx, .18); anchors.verticalCenter: parent.verticalCenter
            Rectangle { height: 8; radius: 4; color: i.q.cor; width: Math.max(4, parent.width * Math.min(100, i.q.v) / 100); Behavior on width { NumberAnimation { duration: 500 } } } }
        WTxt { text: i.q.t; t: 14; width: c.valor; horizontalAlignment: Text.AlignRight; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter } } } }
