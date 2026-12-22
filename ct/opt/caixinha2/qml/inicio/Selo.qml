import QtQuick
import ".."
Rectangle { id: s; property string icone; property color fundo: "white"; property color tinta: "black"; signal tocou(); width: 32; height: 32; radius: 16; color: fundo; border.width: 1; border.color: "#30000000"
    Icone { text: s.icone; tam: 19; color: s.tinta; anchors.centerIn: parent } MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: s.tocou() } }
