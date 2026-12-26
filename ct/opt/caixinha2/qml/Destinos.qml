import QtQuick
// o que da para fazer com o app que esta no dedo, alem de abrir: uma faixa so, logo acima da barra.
// O destino embaixo do dedo acende, puxa o icone (Arrasto.qml) e os outros recuam
Item { id: d
    property var itens: []           // [zona, icone, texto, cor]
    readonly property bool deitada: false      // a faixa e uma so em qualquer monitor
    readonly property bool aoLado: raiz.gaveta && !gavetaItem.recua && arrasto.de !== "barra"      // com a gaveta aberta fica ao lado dela, so com o Cancelar
    readonly property var vistos: aoLado ? itens.slice(0, 1) : itens
    readonly property bool vista: arrasto.ativo && !arrasto.voltando && arrasto.zona !== ""
    readonly property real alt: deitada ? 60 : 92
    readonly property real topo: raiz.height - 74 - 12 - alt
    readonly property real cada: Math.min(150, (raiz.width - 40) / Math.max(1, vistos.length))      // cada destino: sempre este tamanho, venha o app de onde vier
    readonly property real livre: gavetaItem.x + gavetaItem.width
    readonly property real larg: aoLado ? Math.max(118, Math.min(cada, raiz.width - livre - 20)) : cada * vistos.length
    anchors.fill: parent; visible: f.opacity > 0
    function eh(z) { return z === "cancela" || z === "min" || z === "tira" }
    function prepara(id) {
        var l = [["cancela", "close", "Cancelar", ""]], pasta = id.startsWith("pasta:")
        if (!pasta && arrasto.daParaGuardar(id)) l.push(["min", "keyboard_arrow_down", "Minimizar", ""])
        else if (!pasta && raiz.acha(id) < 0 && cx.temJanela(id)) l.push(["min", "keyboard_arrow_down", "Abrir minimizado", ""])
        else if (!pasta && (arrasto.ehGrupo ? arrasto.de === "outro" : arrasto.abertoLa(id))) l.push(["min", "keyboard_arrow_down", "Trazer minimizado", ""])
        if (arrasto.de === "barra" && barra.fixos.indexOf(id) >= 0) l.push(["tira", "push_pin", "Desafixar", "#D6453D"])
        itens = l }
    function qual(x) { var i = Math.floor((x - f.x) / Math.max(1, f.width) * vistos.length); return vistos[Math.max(0, Math.min(vistos.length - 1, i))][0] }
    function centro(z) { var i = Math.max(0, vistos.findIndex(v => v[0] === z)), w = f.width / Math.max(1, vistos.length); return deitada ? Qt.point(f.x + i * w + 32, topo + alt / 2) : Qt.point(f.x + (i + .5) * w, topo + 35) }

    Rectangle { id: f; width: d.larg; height: d.alt; radius: d.deitada ? 30 : 32; color: Qt.alpha(raiz.barraCor, .95); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
        x: d.aoLado ? d.livre + (raiz.width - d.livre - width) / 2 : (raiz.width - width) / 2; y: d.topo + (d.vista ? 0 : 30); opacity: d.vista ? 1 : 0; scale: d.vista ? 1 : .94
        Behavior on y { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 170 } } Behavior on scale { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
        // a luz corre de um destino para o outro
        Rectangle { id: luz; readonly property int i: d.vistos.findIndex(v => v[0] === arrasto.zona); property int ult: 0; onIChanged: if (i >= 0) ult = i
            readonly property real w: f.width / Math.max(1, d.vistos.length); readonly property var de: d.vistos[Math.min(ult, d.vistos.length - 1)] || ["", "", "", ""]
            x: ult * w + 5; y: 5; width: w - 10; height: f.height - 10; radius: f.radius - 5; opacity: i >= 0 ? 1 : 0; color: de[3] || (de[0] === "min" ? raiz.realce : Qt.rgba(1, 1, 1, .2))
            Behavior on x { enabled: luz.opacity > .3; NumberAnimation { duration: 200; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 150 } } Behavior on color { ColorAnimation { duration: 180 } } }
        Repeater { model: d.vistos
            Item { id: q; required property var modelData; required property int index; readonly property bool aceso: arrasto.zona === modelData[0]; readonly property bool outro: luz.i >= 0 && !aceso
                readonly property color tinta: aceso && modelData[0] === "min" ? raiz.sobreRealce : "white"
                x: index * width; width: f.width / Math.max(1, d.vistos.length); height: f.height; opacity: outro ? .5 : 1; Behavior on opacity { NumberAnimation { duration: 150 } }
                // embaixo do icone do app o desenho do destino se apaga: quem fica no lugar e o proprio app
                Rectangle { width: 42; height: 42; radius: 21; x: d.deitada ? 11 : (q.width - 42) / 2; y: d.deitada ? 9 : 14; color: Qt.rgba(1, 1, 1, .12); opacity: q.aceso ? 0 : 1; scale: q.aceso ? 1.5 : 1
                    Behavior on opacity { NumberAnimation { duration: 140 } } Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                    Icone { anchors.centerIn: parent; text: q.modelData[1]; tam: 24 } }
                Txt { text: q.modelData[2]; tam: d.deitada ? 15 : 14; font.weight: q.aceso ? Font.DemiBold : Font.Medium; color: q.tinta; elide: Text.ElideRight; width: Math.min(implicitWidth, q.width - (d.deitada ? 74 : 12))
                    x: d.deitada ? 64 : (q.width - width) / 2; y: d.deitada ? (q.height - height) / 2 : 64 } } } }
}
