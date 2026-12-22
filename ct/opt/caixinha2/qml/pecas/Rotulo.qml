import QtQuick
import ".."
Item { id: r; property alias text: t.text; default property alias ponta: p.data; width: parent ? parent.width : 400; height: Math.max(26, p.height)
    Txt { id: t; x: 4; tam: 14; opacity: .85; anchors.verticalCenter: parent.verticalCenter }
    Row { id: p; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8 } }
