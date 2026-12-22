import QtQuick
// previa de onde o app vai abrir: nasce no dedo e corre ate a area. E os botoes de desistir / desafixar
Item {
    id: zn
    readonly property string zona: arrasto.ativo ? arrasto.zona : ""
    readonly property bool area: zona === "cima" || zona === "baixo" || zona === "cheia"
    property real rx; property real ry; property real rw; property real rh
    property real op: 0
    property string nome
    anchors.fill: parent
    visible: op > 0 || zona !== "" || bc.opacity > 0

    onZonaChanged: {
        var n = { cima: raiz.nomeMetade("cima"), cheia: "Tela cheia", baixo: raiz.nomeMetade("baixo") }[zona]
        if (!n) return
        if (op <= 0) { rx = arrasto.fx - 40; ry = arrasto.fy - 40; rw = 80; rh = 80 }
        nome = n
    }
    function alvo() {
        var w = raiz.width, h = raiz.areaH
        if (raiz.paisagem && zona === "cima") return [10, 10, w / 2 - 15, h - 20]
        if (raiz.paisagem && zona === "baixo") return [w / 2 + 5, 10, w / 2 - 15, h - 20]
        if (zona === "cima") return [10, 10, w - 20, h / 2 - 15]
        if (zona === "baixo") return [10, h / 2 + 5, w - 20, h / 2 - 15]
        if (zona === "cheia") return [10, 10, w - 20, h - 20]
        if (zona === "cancela") return [bc.x + bc.width / 2 - 20, bc.y + 20, 40, 1]
        if (zona === "tira") return [bt.x + bt.width / 2 - 20, bt.y + 20, 40, 1]
        if (zona === "barra") return [arrasto.fx - 20, arrasto.fy, 40, 1]
        return [rx, ry, rw, rh]
    }
    FrameAnimation {
        running: zn.visible
        onTriggered: {
            var dt = Math.min(.05, frameTime), k = 1 - Math.pow(.0005, dt), a = zn.alvo()   // rapido e macio (~90% em 0,3 s)
            zn.rx += (a[0] - zn.rx) * k; zn.ry += (a[1] - zn.ry) * k; zn.rw += (a[2] - zn.rw) * k; zn.rh += (a[3] - zn.rh) * k
            zn.op = Math.max(0, Math.min(1, zn.op + dt * (zn.area ? 6 : -6)))
        }
    }
    Rectangle {
        x: zn.rx; y: zn.ry; width: Math.max(1, zn.rw); height: Math.max(1, zn.rh); radius: Math.min(22, height / 2); opacity: zn.op
        color: Qt.rgba(1, 1, 1, .16); border.width: 2; border.color: Qt.rgba(1, 1, 1, .6)
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter; y: 22; width: rt.implicitWidth + 36; height: 38; radius: 19
            visible: parent.width > width; color: Qt.alpha(raiz.painel, .94)
            Txt { id: rt; anchors.centerIn: parent; text: zn.nome; tam: 15; font.weight: Font.Medium }
        }
    }

    component Botao: Rectangle {
        id: q
        property string ic
        property string t
        property bool ver: false
        property bool aceso: false
        width: qr.width + 44; height: 46; radius: 23; y: raiz.height - (raiz.paisagem ? 132 : 152)
        color: aceso ? "#d6453d" : Qt.alpha(raiz.painel, .94); border.width: 1; border.color: Qt.rgba(1, 1, 1, aceso ? 0 : .18)
        scale: aceso ? 1.1 : 1; opacity: ver ? 1 : 0
        Behavior on color { ColorAnimation { duration: 150 } }
        Behavior on scale { NumberAnimation { duration: 150 } }
        Behavior on opacity { NumberAnimation { duration: 160 } }
        Row {
            id: qr; anchors.centerIn: parent; spacing: 8
            Icone { text: q.ic; tam: 20; height: 24 }
            Txt { text: q.t; tam: 15; font.weight: Font.Medium; height: 24; verticalAlignment: Text.AlignVCenter }
        }
    }
    Botao { id: bc; ver: zn.zona !== ""; ic: "close"; t: arrasto.podeTirar || raiz.gaveta ? "Cancelar" : "Soltar aqui para cancelar"; x: (raiz.gaveta ? (gavetaItem.x + gavetaItem.width + raiz.width) / 2 : arrasto.podeTirar ? raiz.width / 4 : raiz.width / 2) - width / 2; aceso: zn.zona === "cancela" }   // com a gaveta aberta fica ao lado dela
    Botao { id: bt; ic: "push_pin"; t: "Desafixar da barra"; ver: zn.zona !== "" && arrasto.podeTirar; x: raiz.width * .736 - width / 2; aceso: zn.zona === "tira" }
}
