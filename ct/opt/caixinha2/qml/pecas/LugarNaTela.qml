import QtQuick
import ".."
// seis telinhas: onde o aviso aparece. valor: c/b (em cima, embaixo) + e/c/d (esquerda, centro, direita)
Grid { id: g; property string valor; property bool largo: false; signal mudou(string v)      // largo: ocupa a largura toda, o lado nao conta
    columns: 3; spacing: 8; width: parent ? parent.width : 400
    Repeater { model: ["ce", "cc", "cd", "be", "bc", "bd"]; Rectangle { id: q; required property string modelData; readonly property bool on: g.largo ? modelData[0] === g.valor[0] : modelData === g.valor
        width: (g.width - 16) / 3; height: 60; radius: 16; color: on ? raiz.realce : Qt.rgba(1, 1, 1, mq.pressed ? .24 : .12)
        Rectangle { width: g.largo ? parent.width - 20 : parent.width * .4; height: 14; radius: 5; color: q.on ? raiz.sobreRealce : "#A0FFFFFF"; y: q.modelData[0] === "c" ? 10 : 36
            x: g.largo ? 10 : q.modelData[1] === "e" ? 10 : q.modelData[1] === "c" ? (parent.width - width) / 2 : parent.width - width - 10 }
        MouseArea { id: mq; anchors.fill: parent; onClicked: g.mudou(q.modelData) } } } }
