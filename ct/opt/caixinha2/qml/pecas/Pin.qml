import QtQuick
import ".."
// 4 numeros. modo novo: so devolve o que foi digitado
Column { id: p; property string titulo: "Digite o PIN"; property bool novo: false; property string n; property bool errou: false; spacing: 16; width: 300
    signal certo(); signal digitou(string pin)
    function tecla(k) { errou = false; if (k === "apaga") n = n.slice(0, -1); else if (n.length < 4) n += k
        if (n.length === 4) { var v = n; if (novo) { n = ""; digitou(v) } else if (aj.confere(v)) { n = ""; certo() } else { errou = true; limpa.start() } } }
    Timer { id: limpa; interval: 500; onTriggered: p.n = "" }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 18; font.weight: Font.DemiBold; text: p.errou ? "PIN errado" : p.titulo }
    Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 18; Repeater { model: 4; Rectangle { required property int index; width: 16; height: 16; radius: 8; color: index < p.n.length ? (p.errou ? "#FF8A80" : raiz.realce) : "transparent"; border.width: 2; border.color: p.errou ? "#FF8A80" : raiz.realce } } }
    Grid { anchors.horizontalCenter: parent.horizontalCenter; columns: 3; spacing: 12; Repeater { model: ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "apaga"]
        Rectangle { required property string modelData; width: 80; height: 62; radius: 24; visible: true; opacity: modelData ? 1 : 0; color: Qt.rgba(1, 1, 1, m.pressed ? .3 : .12); Txt { visible: parent.modelData !== "apaga"; anchors.centerIn: parent; text: parent.modelData; tam: 26 } Icone { visible: parent.modelData === "apaga"; anchors.centerIn: parent; text: "backspace" } MouseArea { id: m; anchors.fill: parent; enabled: !!parent.modelData; onClicked: p.tecla(parent.modelData) } } } } }
