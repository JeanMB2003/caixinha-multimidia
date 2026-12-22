import QtQuick
import ".."
import "../widgets/Catalogo.js" as Cat
Column { id: e; property string titulo; spacing: 8; readonly property var ms: p.cheio.membros || []
    function sobe(i, d) { var l = ms.slice(), j = i + d; if (j < 0 || j >= l.length) return; var t = l[i]; l[i] = l[j]; l[j] = t; p.poe("membros", l) }
    function poeNovo(tipo, cfg) { var n = +ini.novoUid().slice(1); p.pilha.reduce((l, a) => l.concat(Cat.uids(a.cfg.membros || [])), Cat.uids(ms)).forEach(u => n = Math.max(n, (+String(u).slice(1) || 0) + 1)); p.poe("membros", ms.concat([{ uid: "w" + n, tipo: tipo, cfg: cfg }])) }
    Txt { text: e.titulo; tam: 14; opacity: .8 }
    Rectangle { width: parent.width; height: co.height + 12; radius: 18; color: Qt.rgba(1, 1, 1, .07)
        Column { id: co; x: 14; y: 6; width: parent.width - 28
            Repeater { model: e.ms.length; Item { id: l; required property int index; readonly property var m: e.ms[index]; readonly property var t: Cat.T[m.tipo]; width: co.width; height: 58
                Rectangle { width: 38; height: 38; radius: 19; anchors.verticalCenter: parent.verticalCenter; color: "#078A7B"; Icone { text: l.t.icone; tam: 21; anchors.centerIn: parent } }
                Column { x: 50; width: parent.width - 50 - 200; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: Cat.nomeDe(l.m); tam: 15; font.weight: Font.DemiBold } Txt { width: parent.width; text: l.m.tipo === "nativo" ? l.m.cfg.nome : Cat.estilo(l.m.tipo, l.m.cfg.estilo)[1]; tam: 12; opacity: .7 } }
                Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 6; Redondo { icone: "keyboard_arrow_up"; tam: 42; opacity: l.index ? 1 : .3; onTocou: e.sobe(l.index, -1) } Redondo { icone: "keyboard_arrow_down"; tam: 42; opacity: l.index < e.ms.length - 1 ? 1 : .3; onTocou: e.sobe(l.index, 1) }
                    Redondo { icone: "tune"; tam: 42; onTocou: p.entra(l.index) } Redondo { icone: "remove"; tam: 42; onTocou: p.poe("membros", e.ms.filter((x, i) => i !== l.index)) } } } }
            BotaoTexto { width: parent.width; icone: "add"; texto: "Adicionar ao grupo"; onTocou: galeria.abre("", (t, c) => e.poeNovo(t, c)) } } } }
