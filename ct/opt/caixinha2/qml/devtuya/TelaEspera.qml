import QtQuick
import ".."
// abrindo, sem contato com os aparelhos, ou nenhum aparelho ainda
Tela { id: t; temVolta: false; titulo: "Tuya Local"; readonly property bool parou: dv.tela === "parou"; readonly property bool vazio: dv.tela === "vazio"
    sub: parou ? "Sem contato" : vazio ? "" : "Procurando os aparelhos…"; ponto: parou ? "#E5534B" : "transparent"
    Repeater { model: t.parou || t.vazio ? 0 : [132, 132, 132, 68, 68]; Rectangle { required property var modelData; width: parent.width; height: modelData; radius: 22; color: Qt.rgba(1, 1, 1, .07) } }
    Column { visible: t.parou || t.vazio; width: parent.width; topPadding: 150; spacing: 12
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: 84; height: 84; radius: 42; color: t.parou ? "#B5443C" : "#3b86dc"; Icone { anchors.centerIn: parent; text: t.parou ? "sync_problem" : "lightbulb"; tam: 42 } }
        Txt { width: parent.width; topPadding: 8; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; tam: 21; font.weight: Font.DemiBold; text: t.parou ? "A caixinha perdeu contato com os aparelhos" : "Nenhum aparelho ainda" }
        Txt { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(440, parent.width - 30); horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .85; text: t.parou ? "Os interruptores da parede continuam funcionando. Ela está tentando de novo sozinha." : "Traga as luzes, tomadas e câmeras que você já usa no app Tuya ou Smart Life." }
        Item { width: 1; height: 6 }
        BotaoTexto { visible: t.vazio; anchors.horizontalCenter: parent.horizontalCenter; destaque: true; icone: "add"; texto: "Adicionar aparelho"; onTocou: dv.pagina = "entra" } } }
