import QtQuick
import ".."
import "Cores.js" as C
// quadradinho colorido do link: a inicial ou um icone
Rectangle { id: s; property var dado: ({}); property real tam: 48; width: tam; height: tam; radius: tam * .28; color: C.cor(dado); readonly property bool letra: !dado.glifo || dado.glifo === "public"
    Txt { visible: s.letra; anchors.centerIn: parent; text: (s.dado.nome || "?").charAt(0).toUpperCase(); tam: s.tam * .46; font.weight: Font.Bold } Icone { visible: !s.letra; anchors.centerIn: parent; text: s.dado.glifo || ""; tam: s.tam * .56 } }
