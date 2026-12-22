import QtQuick
// grupo de linhas; o risco entre elas sai sozinho (Lin.qml)
Rectangle { id: c; default property alias dentro: co.data; property alias coluna: co
    width: parent ? parent.width : 400; height: co.height + 12; radius: 22; color: Qt.rgba(1, 1, 1, .08)
    Column { id: co; x: 14; y: 6; width: c.width - 28 } }
