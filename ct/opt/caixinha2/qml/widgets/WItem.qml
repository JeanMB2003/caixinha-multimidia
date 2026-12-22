import QtQuick
import ".."
// linha com bolinha, nome, estado e algo na ponta
Item { id: i; property string icone; property color cor: "#2F6FE4"; property string nome; property string sub; property bool ligado: true; default property alias ponta: pt.data
    height: 58
    Rectangle { width: 40; height: 40; radius: 20; color: i.ligado ? i.cor : w.leve; anchors.verticalCenter: parent.verticalCenter; Icone { text: i.icone; tam: 21; anchors.centerIn: parent; color: i.ligado ? "white" : w.tx } }
    Column { x: 54; width: i.width - 54 - pt.width - 10; anchors.verticalCenter: parent.verticalCenter
        WTxt { width: parent.width; text: i.nome; t: 15; font.weight: Font.DemiBold } WTxt { visible: text !== ""; width: parent.width; text: i.sub; t: 13; opacity: .75 } }
    Item { id: pt; width: childrenRect.width; height: childrenRect.height; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter } }
