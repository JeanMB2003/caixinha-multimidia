import QtQuick
import ".."
// quadradinho (ou bolinha) de escolha, na ponta da linha
Rectangle { property bool on: false; property bool um: false; width: 28; height: 28; radius: um ? 14 : 9; color: on ? raiz.realce : "transparent"; border.width: on ? 0 : 2; border.color: Qt.rgba(1, 1, 1, .65); anchors.verticalCenter: parent ? parent.verticalCenter : undefined
    Icone { visible: parent.on; anchors.centerIn: parent; text: "check"; tam: 20; color: raiz.sobreRealce } }
