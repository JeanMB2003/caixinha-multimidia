import QtQuick
import ".."
// aparelhos do Home Assistant: os escolhidos em cima (setas mudam a ordem), o resto embaixo
Column { id: e; property bool varios: true; property string titulo; property string chave; spacing: 8
    readonly property var esc: { var v = p.cheio[chave]; return varios ? v || [] : v ? [v] : [] }
    property bool todos: false
    readonly property var resto: { var a = raiz.aparelhos; return Object.keys(a).filter(x => esc.indexOf(x) < 0 && (todos || x.startsWith("light.") || x.startsWith("cover."))).sort((x, y) => a[x].nome.localeCompare(a[y].nome)) }
    function troca(id) { if (!varios) return p.poe(chave, id); var l = esc.slice(), i = l.indexOf(id); if (i >= 0) l.splice(i, 1); else l.push(id); p.poe(chave, l) }
    function sobe(id, d) { var l = esc.slice(), i = l.indexOf(id), j = i + d; if (j < 0 || j >= l.length) return; l[i] = l[j]; l[j] = id; p.poe(chave, l) }
    Txt { text: e.titulo; tam: 14; opacity: .8 }
    Rectangle { width: parent.width; height: co.height + 12; radius: 18; color: Qt.rgba(1, 1, 1, .07)
        Column { id: co; x: 14; y: 6; width: parent.width - 28
            Repeater { id: fm1; readonly property var de: e.esc.concat(e.resto); model: de.length; Item { id: l; readonly property string modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ""; required property int index; readonly property bool on: index < e.esc.length; readonly property var a: raiz.aparelhos[modelData]; width: co.width; height: 56
                Rectangle { width: 38; height: 38; radius: 19; anchors.verticalCenter: parent.verticalCenter; color: l.on ? "#B2387E" : Qt.rgba(1, 1, 1, .14); Text { anchors.centerIn: parent; text: l.a ? l.a.ic : "?"; font.family: "Material Design Icons"; font.pixelSize: 21; color: "white" } }
                Column { x: 50; width: parent.width - 50 - 160; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: l.a ? l.a.nome : l.modelData; tam: 15; font.weight: Font.DemiBold } Txt { width: parent.width; text: l.a ? l.a.estado : "Não encontrado"; tam: 12; opacity: .7 } }
                MouseArea { anchors.fill: parent; onClicked: e.troca(l.modelData) }
                Row { visible: l.on && e.varios && e.esc.length > 1; anchors.right: parent.right; anchors.rightMargin: 62; anchors.verticalCenter: parent.verticalCenter; spacing: 4; Redondo { icone: "keyboard_arrow_up"; tam: 40; opacity: l.index ? 1 : .3; onTocou: e.sobe(l.modelData, -1) } Redondo { icone: "keyboard_arrow_down"; tam: 40; opacity: l.index < e.esc.length - 1 ? 1 : .3; onTocou: e.sobe(l.modelData, 1) } }
                Chave { visible: e.varios; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; v: l.on; onMudou: e.troca(l.modelData) }
                Icone { visible: !e.varios; text: l.on ? "radio_button_checked" : "radio_button_unchecked"; color: l.on ? raiz.realce : "white"; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter } } }
            BotaoTexto { visible: !e.todos; width: parent.width; height: 48; icone: "expand_more"; texto: "Mostrar todos os aparelhos"; onTocou: e.todos = true } } } }
