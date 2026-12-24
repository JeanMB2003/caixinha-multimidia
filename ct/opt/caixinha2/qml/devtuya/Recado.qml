import QtQuick
import ".."
// recado com icone, e um botao se precisar. toca: o recado inteiro e um botao
Rectangle { id: r; property string icone: "info"; property string titulo; property string texto; property string botao; property bool toca: false; property color tom: "#E0A21A"; signal tocou()
    width: parent ? parent.width : 400; height: co.height + 28; radius: 22; color: Qt.rgba(tom.r, tom.g, tom.b, m.pressed ? .32 : .22)
    MouseArea { id: m; anchors.fill: parent; enabled: r.toca; onClicked: r.tocou() }
    Icone { x: 16; y: r.toca ? (r.height - height) / 2 : 14; text: r.icone; tam: 24 }
    Column { id: co; x: 54; y: 14; width: parent.width - x - (r.toca ? 46 : 16); spacing: 4
        Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 3; tam: 16; font.weight: Font.DemiBold; text: r.titulo }
        Txt { width: parent.width; visible: !!text; wrapMode: Text.Wrap; maximumLineCount: 4; tam: 14; opacity: .85; text: r.texto }
        Item { visible: !!r.botao; width: 1; height: 4 }
        BotaoTexto { visible: !!r.botao; texto: r.botao; onTocou: r.tocou() } }
    Icone { visible: r.toca; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; text: "chevron_right"; tam: 24 } }
