import QtQuick
import ".."
import "../pecas"
import "Tempo.js" as T
Rola { id: r
    Txt { visible: !tp.alarmes.length; width: r.width; horizontalAlignment: Text.AlignHCenter; topPadding: 120; opacity: .7; text: "Nenhum alarme. Toque no + para criar" }
    Repeater { model: tp.alarmes
        Rectangle { id: a; required property var modelData; readonly property var luz: raiz.aparelhos[modelData.luz]; width: r.width; height: co.height + 32; radius: 26; color: Qt.rgba(1, 1, 1, modelData.on ? .13 : .06); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
            MouseArea { anchors.fill: parent; onClicked: { p.editando = a.modelData; p.folha = "alarme" } }
            Column { id: co; x: 22; y: 16; spacing: 2; opacity: a.modelData.on ? 1 : .55
                Txt { visible: !!text; text: a.modelData.nome; tam: 15; font.weight: Font.DemiBold } Txt { text: T.dois(a.modelData.h) + ":" + T.dois(a.modelData.m); tam: 54; font.weight: Font.Light } Txt { text: T.dias(a.modelData.dias); tam: 14; font.weight: Font.DemiBold; color: a.modelData.on ? raiz.realce : "white" }
                Txt { visible: !!a.luz; topPadding: 6; text: a.luz ? "Acende " + a.luz.nome : ""; tam: 13; opacity: .8 } }
            Chave { anchors.right: parent.right; anchors.rightMargin: 22; valor: a.modelData.on; onMudou: v => tp.ligaAlarme(a.modelData.id, v) } } } }
