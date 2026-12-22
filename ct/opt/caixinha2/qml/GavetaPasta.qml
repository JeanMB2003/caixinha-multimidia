import QtQuick
// pasta aberta, por cima da grade e em volta do icone dela. Fica viva (so transparente) enquanto um app puxado dela esta no dedo
Rectangle {
    id: c
    readonly property var g: gavetaItem
    readonly property alias folha: pf
    property int colunas: Math.max(2, Math.min(4, g.pApps.length))
    property int linhas: Math.max(1, Math.min(4, Math.ceil(g.pApps.length / colunas)))
    property point c0
    width: colunas * g.cw; height: 62 + linhas * g.ch
    x: Math.max(18, Math.min(502 - width, c0.x - width / 2)); y: Math.max(68, Math.min(608 - height, c0.y - 92))
    radius: 24; color: Qt.rgba(1, 1, 1, .10); border.width: 1; border.color: Qt.rgba(1, 1, 1, .08)
    opacity: g.pasta ? 1 : 0; visible: opacity > 0 || (arrasto.ativo && arrasto.de === "pasta")
    scale: g.pasta ? 1 : .8
    Behavior on opacity { NumberAnimation { duration: 150 } }
    Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    Connections {
        target: c.g
        function onPastaChanged() { if (!c.g.pasta) return; var p = c.g.centro("pasta:" + c.g.pasta), o = c.g.mapToItem(raiz, 0, 0); c.c0 = Qt.point(p.x - o.x, p.y - o.y) }
    }
    MouseArea { anchors.fill: parent; enabled: c.g.pasta !== "" }
    Rectangle {
        x: 24; y: 10; width: parent.width - 48; height: 38; radius: 10; color: c.g.campo === "nome" ? Qt.rgba(1, 1, 1, .12) : "transparent"
        Txt {
            readonly property string n: c.g.pasta && c.g.pastas[c.g.pasta] ? c.g.pastas[c.g.pasta].nome : ""
            anchors.centerIn: parent; width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; tam: 16; font.weight: Font.Medium
            text: n || "Sem nome"; opacity: n ? 1 : .55
        }
        MouseArea { anchors.fill: parent; enabled: c.g.pasta !== ""; onClicked: c.g.escreve("nome") }
    }
    Flickable {
        y: 54; width: parent.width; height: c.linhas * c.g.ch; clip: true; contentHeight: pf.height
        Item {
            id: pf; width: parent.width; height: Math.ceil(c.g.pApps.length / c.colunas) * c.g.ch
            Repeater {
                model: c.g.pApps
                GavetaApp { required property string modelData; ident: modelData; de: "pasta"; colunas: c.colunas; lugar: Math.max(0, c.g.pOrdem.indexOf(modelData)) }
            }
        }
    }
}
