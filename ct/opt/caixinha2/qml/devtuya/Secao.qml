import QtQuick
import ".."
// titulo de um pedaco da tela, com o que vier na ponta
Item { id: s; property string texto; default property alias ponta: p.data; width: parent ? parent.width : 400; height: Math.max(30, p.height)
    Txt { x: 4; width: parent.width - 8 - p.width; anchors.verticalCenter: parent.verticalCenter; text: s.texto; tam: 16; font.weight: Font.DemiBold }
    Row { id: p; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8 } }
