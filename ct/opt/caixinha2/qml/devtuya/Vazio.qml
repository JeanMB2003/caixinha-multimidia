import QtQuick
import ".."
// tela sem lista: um icone grande, uma frase e o que da para fazer
Column { id: z; property string icone; property color cor: "#5F6B8A"; property string titulo; property string texto; default property alias dentro: b.data; width: parent ? parent.width : 400; topPadding: Math.max(30, dv.height * .14); spacing: 12
    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 84; height: 84; radius: 42; color: z.cor; Icone { anchors.centerIn: parent; text: z.icone; tam: 42 } }
    Txt { width: parent.width; topPadding: 8; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 3; tam: 21; font.weight: Font.DemiBold; text: z.titulo }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(440, parent.width - 30); horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 6; opacity: .85; text: z.texto }
    Row { id: b; anchors.horizontalCenter: parent.horizontalCenter; topPadding: 6; spacing: 10 } }
