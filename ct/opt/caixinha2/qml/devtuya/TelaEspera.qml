import QtQuick
import ".."
// abrindo, ou sem contato com os aparelhos
Tela { id: t; titulo: "Casa"; readonly property bool parou: dv.tela === "parou"
    sub: parou ? "Sem contato" : "Procurando os aparelhos…"; ponto: parou ? "#E5534B" : "transparent"
    Repeater { model: t.parou ? 0 : [132, 132, 132, 68, 68]; Rectangle { required property var modelData; width: parent.width; height: modelData; radius: 22; color: Qt.rgba(1, 1, 1, .07) } }
    Vazio { visible: t.parou; icone: "sync_problem"; cor: "#B5443C"; titulo: "A caixinha perdeu contato com os aparelhos"; texto: "Os interruptores da parede continuam funcionando. Ela está tentando de novo sozinha." } }
