import QtQuick
import ".."
Rectangle {
    id: r
    property string texto
    property string icone
    property bool aceso: false
    signal tocou()
    implicitWidth: l.width + 28; width: implicitWidth; height: 38; radius: 19; color: aceso ? w.ac : Qt.alpha(w.tx, m.pressed ? .24 : .12)
    Row { id: l; anchors.centerIn: parent; spacing: 6
        Icone { visible: !!r.icone; text: r.icone; tam: 18; color: r.aceso ? w.sobreAc : w.tx; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: r.texto; tam: 14 * Math.min(1.15, w.et); font.weight: Font.DemiBold; color: r.aceso ? w.sobreAc : w.tx; anchors.verticalCenter: parent.verticalCenter } }
    MouseArea { id: m; anchors.fill: parent; anchors.margins: -3; onClicked: r.tocou() }
}
