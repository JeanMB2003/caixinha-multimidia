import QtQuick
Rectangle { id: c; property bool v: false; signal mudou(bool v); width: 54; height: 30; radius: 15; color: v ? raiz.realce : Qt.rgba(1, 1, 1, .28); Behavior on color { ColorAnimation { duration: 140 } }
    Rectangle { width: 24; height: 24; radius: 12; y: 3; x: c.v ? 27 : 3; color: c.v ? raiz.sobreRealce : "white"; Behavior on x { NumberAnimation { duration: 140 } } } MouseArea { anchors.fill: parent; anchors.margins: -10; onClicked: c.mudou(!c.v) } }
