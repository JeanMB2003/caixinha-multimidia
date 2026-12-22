import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: pc; spacing: 18; readonly property var c: pes.cad; readonly property bool grava: c.fase === "gravando"
    Component.onDestruction: pes.desiste()
    property bool viu: false; onVisibleChanged: if (visible) viu = true; else if (viu) pes.desiste()        // enquanto a pagina monta ela ainda nao aparece
    Connections { target: pes; function onAcabou() { a.vai("pessoas") } }
    Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 14; opacity: .8; text: pc.c.nome ? pc.c.nome + " · frase " + (pc.c.n + 1) + " de " + pc.c.total : "" }
    Rectangle { width: parent.width; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, .18); Rectangle { height: 8; radius: 4; color: raiz.realce; width: Math.max(8, parent.width * (pc.c.n || 0) / (pc.c.total || 1)); Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } } } }
    Item { width: parent.width; height: a.solto ? 112 : 150; Txt { anchors.centerIn: parent; width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 4; tam: a.solto ? 22 : 30; font.weight: Font.DemiBold; text: pc.c.frase || "" } }
    Rectangle { width: 120; height: 120; radius: 60; anchors.horizontalCenter: parent.horizontalCenter; color: pc.grava ? "#D6453D" : Qt.rgba(1, 1, 1, mm.pressed ? .26 : .12); opacity: pc.c.fase === "mandando" || pc.c.fase === "abrindo" ? .4 : 1; Behavior on color { ColorAnimation { duration: 140 } }
        Icone { anchors.centerIn: parent; text: pc.grava ? "stop" : "mic"; tam: 52 } MouseArea { id: mm; anchors.fill: parent; onClicked: pes.grava() } }
    Row { spacing: 4; Repeater { model: 24; Rectangle { required property int index; readonly property bool on: pc.grava && 20 * Math.log10(Math.max(.0001, pes.nivel)) > -48 + index * 2; width: (pc.width - 23 * 4) / 24; height: 20; radius: 4; color: on ? index < 19 ? "#5DCAA5" : index < 22 ? "#EF9F27" : "#E24B4A" : Qt.rgba(1, 1, 1, .12) } } }
    Txt { width: parent.width; height: 40; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; tam: 14; opacity: .85; text: pc.c.dica || "" }
    Row { spacing: 12; opacity: pc.c.fase === "gravado" ? 1 : .4; BotaoTexto { width: (pc.width - 12) / 2; texto: "Repetir"; onTocou: pes.repete() } BotaoTexto { width: (pc.width - 12) / 2; destaque: true; texto: pc.c.n + 1 === pc.c.total ? "Terminar" : "Próxima"; onTocou: pes.proxima() } } }
