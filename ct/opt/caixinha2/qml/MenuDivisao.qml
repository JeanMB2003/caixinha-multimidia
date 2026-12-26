import QtQuick
// tocar na pilula da divisao: um cartao nasce dela, recortado, com um app de cada lado e, no meio, o que vale para os dois. Com tres monitores ou mais, "Outro monitor" vira a pagina
Item { id: m; property bool aberto: false; anchors.fill: parent; visible: k > 0; enabled: aberto
    property real k: aberto ? 1 : 0; Behavior on k { NumberAnimation { duration: m.aberto ? 260 : 150; easing.type: Easing.OutCubic } }
    property var quem: [0, 0]                 // guardado ao abrir: fechando, o cartao nao muda por dentro
    property var outros: []; property real divisa: 0; property bool envia: false; onAbertoChanged: if (aberto) { desliza.enabled = false; envia = false; desliza.enabled = true; quem = [raiz.a, raiz.b]; divisa = pux.onde; outros = raiz.a && raiz.b ? raiz.casa.mons.filter(x => x.n !== raiz.num) : [] }
    property real pk: envia ? 1 : 0; Behavior on pk { id: desliza; NumberAnimation { duration: 260; easing.type: Easing.BezierSpline; easing.bezierCurve: [.2, 0, 0, 1, 1, 1] } }
    function faz(f) { aberto = false; f() }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: m.aberto = false; onWheel: {} }
    Rectangle { id: c; readonly property real px: raiz.paisagem ? m.divisa : raiz.width / 2; readonly property real py: raiz.paisagem ? raiz.areaH / 2 : m.divisa
        readonly property real h: 230; readonly property real cx: Math.max(12, Math.min(raiz.width - 412, px - 200)); readonly property real cy: Math.max(12, Math.min(raiz.height - h - 90, py - h / 2))
        readonly property real w0: raiz.paisagem ? 4 : 72; readonly property real h0: raiz.paisagem ? 72 : 4      // a pilula
        x: px - w0 / 2 + (cx - px + w0 / 2) * m.k; y: py - h0 / 2 + (cy - py + h0 / 2) * m.k; width: w0 + (400 - w0) * m.k; height: h0 + (h - h0) * m.k; radius: Math.min(30, width / 2, height / 2); color: Qt.rgba(raiz.painel.r, raiz.painel.g, raiz.painel.b, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .22)
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
        component Linha1: Item { id: l; property int lado; readonly property int u: m.quem[lado]; readonly property string ident: u ? raiz.casa.identDe(u) : ""
            visible: !!ident; width: 380; height: 64
            Bolinha { x: 6; ident: l.ident; tam: 46; anchors.verticalCenter: parent.verticalCenter }
            Column { x: 64; width: l.width - 64 - 104; anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: raiz.casa.nomeApp(l.ident) || l.ident; tam: 17; font.weight: Font.DemiBold } Txt { width: parent.width; text: raiz.paisagem ? (l.lado ? "Na direita" : "Na esquerda") : l.lado ? "Embaixo" : "Em cima"; tam: 13; opacity: .65 } }
            Row { anchors.right: parent.right; anchors.rightMargin: 2; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Redondo { icone: "fullscreen"; tam: 44; onTocou: m.faz(() => raiz.poe(l.u, "cheia")) } Redondo { icone: "close"; tam: 44; onTocou: m.faz(() => raiz.casa.fecha(l.u)) } } }
        readonly property int qts: m.outros.length ? 4 : 3; readonly property real um: (380 - 8 * (qts - 1)) / (m.outros.length ? 4.25 : 3)
        component Geral: Item { id: g; property string icone; property string texto; signal tocou(); width: c.um; height: 66
            Rectangle { anchors.fill: parent; radius: 22; color: Qt.rgba(1, 1, 1, mg.pressed ? .25 : mg.containsMouse ? .2 : .12); scale: mg.pressed ? .95 : 1; Behavior on color { ColorAnimation { duration: 140 } } Behavior on scale { NumberAnimation { duration: 110 } }
                Icone { y: 10; anchors.horizontalCenter: parent.horizontalCenter; text: g.icone; tam: 24 } Txt { y: 38; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: g.texto; tam: 13; font.weight: Font.Medium } }
            MouseArea { id: mg; anchors.fill: parent; hoverEnabled: true; onClicked: g.tocou() } }
        Item { anchors.fill: parent; anchors.margins: 1; clip: true
            Item { x: c.cx - c.x - 1 - 400 * m.pk; y: c.cy - c.y - 1; width: 400; height: c.h; visible: m.pk < 1
                Linha1 { x: 10; y: 10; lado: 0 }
                Row { x: 10; y: 82; spacing: 8
                    Geral { icone: raiz.paisagem ? "swap_horiz" : "swap_vert"; texto: "Inverter"; onTocou: m.faz(raiz.inverte) }
                    Geral { icone: raiz.paisagem ? "vertical_split" : "horizontal_split"; texto: "Meio a meio"; onTocou: m.faz(() => { raiz.corte = encaixe.prende(raiz.vao / 2); encaixe.escolheu(true) }) }
                    Geral { visible: m.outros.length > 0; width: c.um * 1.25; icone: "desktop_windows"; texto: "Outro monitor"; onTocou: if (m.outros.length > 1) m.envia = true; else m.faz(() => raiz.enviaPar(m.outros[0].n)) }
                    Geral { icone: "keyboard_arrow_down"; texto: "Guardar"; onTocou: m.faz(() => raiz.minimiza(raiz.a || raiz.b)) } }
                Linha1 { x: 10; y: 156; lado: 1 } }
            // para qual monitor: cada um com o nome e o desenho de como os dois vao ficar la
            Item { x: c.cx - c.x - 1 + 400 * (1 - m.pk); y: c.cy - c.y - 1; width: 400; height: c.h; visible: m.pk > 0
                Redondo { x: 10; y: 10; icone: "arrow_back"; tam: 44; onTocou: m.envia = false } Txt { x: 66; y: 10; height: 44; verticalAlignment: Text.AlignVCenter; text: "Enviar para"; tam: 17; font.weight: Font.DemiBold }
                Flickable { id: rola; x: 10; y: 64; width: 380; height: 156; contentHeight: gr.height; clip: true; interactive: contentHeight > height + 1; boundsBehavior: Flickable.StopAtBounds
                    readonly property int n: m.outros.length; readonly property int cols: n < 4 ? Math.max(1, n) : n === 4 ? 2 : 3
                    Grid { id: gr; columns: rola.cols; columnSpacing: 8; rowSpacing: 4
                        Repeater { model: m.outros
                            Item { id: mo; required property var modelData; readonly property bool larga: modelData.w > modelData.h; readonly property real ew: Math.min(width - 20, (height - 40) * modelData.w / modelData.h)
                                width: Math.min(186, (380 - 8 * (rola.cols - 1)) / rola.cols); height: rola.n > 3 ? 76 : 156
                                Rectangle { anchors.fill: parent; radius: 22; color: Qt.rgba(1, 1, 1, mm.pressed ? .25 : mm.containsMouse ? .2 : .12); Behavior on color { ColorAnimation { duration: 140 } } }
                                Item { width: mo.ew; height: mo.ew * mo.modelData.h / mo.modelData.w; anchors.horizontalCenter: parent.horizontalCenter; y: (mo.height - 26 - height) / 2
                                    Repeater { model: 2; Rectangle { required property int index; readonly property real f: raiz.corte / raiz.vao; readonly property real t: index ? 1 - f : f; radius: 4; color: Qt.rgba(1, 1, 1, .2)
                                        x: mo.larga && index ? parent.width * f + 1 : 0; y: !mo.larga && index ? parent.height * f + 1 : 0; width: mo.larga ? parent.width * t - 1 : parent.width; height: mo.larga ? parent.height : parent.height * t - 1
                                        Bolinha { anchors.centerIn: parent; ident: m.quem[index] ? raiz.casa.identDe(m.quem[index]) : ""; tam: Math.max(10, Math.min(30, .7 * Math.min(parent.width, parent.height))) } } } }
                                Txt { x: 8; y: mo.height - 24; width: mo.width - 16; horizontalAlignment: Text.AlignHCenter; text: mo.modelData.nome; tam: 13; font.weight: Font.Medium }
                                MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; onClicked: m.faz(() => raiz.enviaPar(mo.modelData.n)) } } } } } } } }
}
