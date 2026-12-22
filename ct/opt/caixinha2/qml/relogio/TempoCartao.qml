import QtQuick
import ".."
import "Tempo.js" as T
// temporizador correndo, em cima da central
Item { id: c; readonly property var t: tp.tempos[0] || null; visible: !!t; height: t ? 74 : 0
    Rectangle { anchors.fill: parent; radius: 28; color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        MouseArea { anchors.fill: parent; onClicked: { raiz.relogioAba = 3; acoes.faz("abrir", "relogio") } }
        Anel { x: 14; y: 13; width: 48; height: 48; esp: 4; v: c.t ? T.resta(c.t, raiz.agora) / c.t.total : 0; Icone { anchors.centerIn: parent; text: "hourglass_top"; tam: 20; color: raiz.realce } }
        Column { x: 76; anchors.verticalCenter: parent.verticalCenter; Txt { width: 200; text: c.t ? (c.t.nome || "Temporizador") + (tp.tempos.length > 1 ? " · mais " + (tp.tempos.length - 1) : "") : ""; tam: 13; opacity: .85 } Txt { text: c.t ? T.conta(T.resta(c.t, raiz.agora)) : ""; tam: 24; font.weight: Font.DemiBold } }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 8; BotaoTexto { height: 44; texto: "+1 min"; onTocou: tp.tempo(c.t.id, "soma") } Redondo { icone: c.t && c.t.fim ? "pause" : "play_arrow"; destaque: true; tam: 44; onTocou: tp.tempo(c.t.id, "pausa") } } } }
