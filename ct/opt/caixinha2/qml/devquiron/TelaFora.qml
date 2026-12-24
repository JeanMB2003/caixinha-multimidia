import QtQuick
import ".."
// o servico nao responde: o app tenta de novo sozinho (devquiron/central.py)
Item { Column { width: Math.min(460, parent.width - 48); anchors.horizontalCenter: parent.horizontalCenter; y: Math.max(12, Math.min(120, (parent.height - height) / 2)); spacing: 10
    Rectangle { width: 84; height: 84; radius: 42; color: "#B5443C"; anchors.horizontalCenter: parent.horizontalCenter; Icone { anchors.centerIn: parent; text: "voice_over_off"; tam: 44 } }
    Txt { width: parent.width; topPadding: 8; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; tam: 21; font.weight: Font.DemiBold; text: "O assistente está fora do ar" }
    Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .85; text: "As luzes e a música continuam funcionando pela tela. A caixinha está tentando de novo sozinha." } } }
