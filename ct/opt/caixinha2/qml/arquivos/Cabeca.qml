import QtQuick
import ".."
// o alto de toda pagina: voltar, titulo, explicacao e os botoes
Item { id: c; property string titulo; property string sub; property bool volta: true; default property alias dentro: dir.data; signal voltou()
    width: parent ? parent.width : 600; height: 78
    Redondo { id: v; visible: c.volta; icone: "arrow_back"; tam: 46; anchors.verticalCenter: parent.verticalCenter; onTocou: c.voltou() }
    Column { x: c.volta ? 60 : 2; width: dir.x - x - 10; anchors.verticalCenter: parent.verticalCenter
        Txt { width: parent.width; text: c.titulo; tam: 26; font.weight: Font.DemiBold; elide: Text.ElideMiddle } Txt { visible: !!c.sub; width: parent.width; text: c.sub; tam: 13; opacity: .72; elide: Text.ElideLeft } }
    Row { id: dir; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8 } }
