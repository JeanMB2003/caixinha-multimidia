import QtQuick
// icone pelo nome (Material Icons) ou simbolo pronto, como os da casa (Material Design Icons).
// A fonte tem de ser a certa: na errada o Qt procura em todas as instaladas e trava a tela 50 ms
Text { property real tam: 24
    font.family: text && text.charCodeAt(0) > 0x7f ? "Material Design Icons" : "Material Icons"
    font.pixelSize: tam; color: "white"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; textFormat: Text.PlainText }
