import QtQuick
// tocar na pilula da divisao: um cartao nasce dela, com um app de cada lado e, no meio, o que vale para os dois
Item { id: m; property bool aberto: false; anchors.fill: parent; visible: k > 0; enabled: aberto
    property real k: aberto ? 1 : 0; Behavior on k { NumberAnimation { duration: m.aberto ? 260 : 150; easing.type: Easing.OutCubic } }
    property var quem: [0, 0]                 // guardado ao abrir: fechando, o cartao nao muda por dentro
    property real divisa: 0; onAbertoChanged: if (aberto) { quem = [raiz.a, raiz.b]; divisa = pux.onde }
    function faz(f) { aberto = false; f() }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: m.aberto = false; onWheel: {} }
    Rectangle { id: c; readonly property real px: raiz.paisagem ? m.divisa : raiz.width / 2; readonly property real py: raiz.paisagem ? raiz.areaH / 2 : m.divisa
        width: 400; height: col.height + 20; radius: 30; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
        x: Math.max(12, Math.min(raiz.width - width - 12, px - width / 2)); y: Math.max(12, Math.min(raiz.height - height - 90, py - height / 2))
        opacity: Math.min(1, m.k * 1.8)
        transform: Scale { origin.x: c.px - c.x; origin.y: c.py - c.y; xScale: .3 + .7 * m.k; yScale: .12 + .88 * m.k }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
        component Linha1: Item { id: l; property int lado; readonly property int u: m.quem[lado]; readonly property string ident: u ? raiz.identDe(u) : ""
            visible: !!ident; width: col.width; height: visible ? 64 : 0; opacity: Math.max(0, m.k * 2 - 1); transform: Translate { y: (l.lado ? 14 : -14) * (1 - m.k) }
            Bolinha { x: 6; ident: l.ident; tam: 46; anchors.verticalCenter: parent.verticalCenter }
            Column { x: 64; width: l.width - 64 - 104; anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: raiz.nomeApp(l.ident) || l.ident; tam: 17; font.weight: Font.DemiBold } Txt { width: parent.width; text: raiz.paisagem ? (l.lado ? "Na direita" : "Na esquerda") : l.lado ? "Embaixo" : "Em cima"; tam: 13; opacity: .65 } }
            Row { anchors.right: parent.right; anchors.rightMargin: 2; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Redondo { icone: "fullscreen"; tam: 44; onTocou: m.faz(() => raiz.poe(l.u, "cheia")) } Redondo { icone: "close"; tam: 44; onTocou: m.faz(() => raiz.fecha(l.u)) } } }
        component Geral: Item { id: g; property string icone; property string texto; signal tocou(); width: (col.width - 16) / 3; height: 66
            Rectangle { anchors.fill: parent; radius: 22; color: Qt.rgba(1, 1, 1, mg.pressed ? .22 : .1); scale: mg.pressed ? .95 : 1; Behavior on color { ColorAnimation { duration: 140 } } Behavior on scale { NumberAnimation { duration: 110 } }
                Icone { y: 10; anchors.horizontalCenter: parent.horizontalCenter; text: g.icone; tam: 24 } Txt { y: 38; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: g.texto; tam: 13; font.weight: Font.Medium } }
            MouseArea { id: mg; anchors.fill: parent; onClicked: g.tocou() } }
        Column { id: col; x: 10; y: 10; width: parent.width - 20; spacing: 8
            Linha1 { lado: 0 }
            Row { spacing: 8; opacity: Math.max(0, m.k * 1.6 - .6)
                Geral { icone: raiz.paisagem ? "swap_horiz" : "swap_vert"; texto: "Inverter"; onTocou: m.faz(() => { var q = raiz.a; raiz.a = raiz.b; raiz.b = q; raiz.versao++ }) }
                Geral { icone: raiz.paisagem ? "vertical_split" : "horizontal_split"; texto: "Meio a meio"; onTocou: m.faz(() => { raiz.corte = encaixe.prende(raiz.vao / 2); encaixe.escolheu(true) }) }
                Geral { icone: "keyboard_arrow_down"; texto: "Guardar"; onTocou: m.faz(() => raiz.minimiza(raiz.a || raiz.b)) } }
            Linha1 { lado: 1 } } }
}
