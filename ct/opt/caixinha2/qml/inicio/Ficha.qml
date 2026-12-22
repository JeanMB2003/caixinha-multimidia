import QtQuick
import ".."
Rectangle { id: r; property string texto; property bool aceso: false; signal tocou(); width: t.width + 34; height: 46; radius: 23; color: aceso ? raiz.realce : Qt.rgba(1, 1, 1, m.pressed ? .22 : .1)
    Txt { id: t; anchors.centerIn: parent; text: r.texto; tam: 15; font.weight: Font.DemiBold; color: r.aceso ? raiz.sobreRealce : "white" } MouseArea { id: m; anchors.fill: parent; onClicked: r.tocou() } }
