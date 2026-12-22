import QtQuick
Item {
    property string ident
    property var a: raiz.app(ident)
    Column { anchors.centerIn: parent; spacing: 14; width: parent.width - 100
        Rectangle { width: 110; height: 110; radius: 55; color: parent.parent.a && parent.parent.a.cor ? parent.parent.a.cor : "#5b6b8c"; anchors.horizontalCenter: parent.horizontalCenter; Icone { text: "construction"; tam: 54; anchors.centerIn: parent } }
        Txt { text: parent.parent.a ? parent.parent.a.nome : ""; tam: 28; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
        Txt { text: "Esta tela ainda não veio para a 2.0"; tam: 17; opacity: .75; anchors.horizontalCenter: parent.horizontalCenter } }
}
