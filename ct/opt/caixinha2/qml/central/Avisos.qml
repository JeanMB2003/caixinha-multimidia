import QtQuick
import ".."
import "../pecas"
import "../avisos"
Rola { id: p
    readonly property var grupos: { var g = [], l = av.lista; for (var i = 0; i < l.length; i++) { var x = g.find(y => y.id === l[i].grupo); if (!x) g.push(x = { id: l[i].grupo, a: l[i], l: [] }); x.l.push(l[i]) } return g }
    Item { visible: !p.grupos.length; width: p.width; height: 260; Column { anchors.centerIn: parent; spacing: 10; Icone { text: "notifications_none"; tam: 54; opacity: .5; anchors.horizontalCenter: parent.horizontalCenter } Txt { text: "Nenhum aviso"; opacity: .7 } } }
    Repeater { model: p.grupos
        Caixa { id: g; required property var modelData
            Item { width: parent.width; height: 42; Bola { a: g.modelData.a.img && g.modelData.a.grupo !== "cam" ? Object.assign({}, g.modelData.a, { img: "" }) : g.modelData.a; tam: 26; anchors.verticalCenter: parent.verticalCenter } Txt { x: 36; text: g.modelData.a.gnome; tam: 14; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                Txt { anchors.right: lp.left; anchors.rightMargin: 10; text: g.modelData.l.length > 1 ? g.modelData.l.length + " avisos" : "1 aviso"; tam: 13; opacity: .75; anchors.verticalCenter: parent.verticalCenter }
                Redondo { id: lp; icone: "close"; tam: 34; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; onTocou: av.limpa(g.modelData.id) } }
            Repeater { model: g.modelData.l; Linha { required property var modelData; a: modelData; grupo: false; width: g.width - 28 } } } }
    Txt { visible: p.grupos.length > 0; width: p.width; horizontalAlignment: Text.AlignHCenter; tam: 13; opacity: .7; text: "Arraste um aviso para o lado para tirar" } }
