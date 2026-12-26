import QtQuick
// previa de onde o app vai abrir. Nasce no dedo e corre ate o lugar de verdade: com a tela dividida (ou um par guardado) as placas
// seguem a divisoria onde ela esta, nao o meio. A outra placa mostra quem fica do outro lado
Item {
    id: zn
    readonly property var jc: raiz.encDela || null      // na caixinha: a janela solta vai virar metade ou tela cheia, com a previa de sempre
    readonly property string zona: arrasto.ativo ? arrasto.zona : jc ? jc.lado : ""
    readonly property bool par: zona === "par"      // o grupo da barra: as duas metades de uma vez
    readonly property bool metade: par || zona === "cima" || zona === "baixo"
    readonly property bool area: metade || zona === "cheia"
    readonly property int uid: jc ? jc.u : arrasto.ident ? raiz.uidDe(arrasto.ident) : 0
    readonly property real corte: arrasto.ehGrupo && !jc ? arrasto.grupoC * raiz.vao : raiz.corteDe(uid)
    readonly property int outro: metade && !par ? raiz.outroDe(uid, zona) : 0
    readonly property bool deitada: raiz.paisagem      // as metades ficam lado a lado
    property real escuro: .42
    property real op: 0              // placas a vista
    property real op2: 0             // a do outro app
    property string nome; property string sub; property string ic
    property string quemFica; property bool vaga: false
    property string lado: "baixo"    // de que lado a placa do outro app esta
    anchors.fill: parent
    visible: op > 0 || zona !== ""

    component Lugar: QtObject { property real x; property real y; property real w; property real h
        function poe(r) { x = r.x; y = r.y; w = r.w; h = r.h }
        function anda(r, k) { x += (r.x - x) * k; y += (r.y - y) * k; w += (r.w - w) * k; h += (r.h - h) * k } }
    Lugar { id: p1 } Lugar { id: p2 }

    function folga(r) { var m = 10; return { x: r.x + (r.x < 2 ? m : 0), y: r.y + (r.y < 2 ? m : 0), w: r.w - (r.x < 2 ? m : 0) - (r.x + r.w > raiz.width - 2 ? m : 0), h: r.h - (r.y < 2 ? m : 0) - (r.y + r.h > raiz.areaH - 2 ? m : 0) } }
    function parte(l) { return folga(raiz.metade(l, corte)) }
    function some(l) { var r = parte(l), pe = !deitada; return pe ? { x: r.x, y: l === "cima" ? r.y : r.y + r.h - 2, w: r.w, h: 2 } : { x: l === "cima" ? r.x : r.x + r.w - 2, y: r.y, w: 2, h: r.h } }      // encostada na borda, fina
    function previa() { return { x: p1.x, y: p1.y, w: Math.max(80, p1.w), h: Math.max(80, p1.h), q: 22 } }
    function alvo() {
        if (metade) return parte(zona)
        if (zona === "cheia") return folga({ x: 0, y: 0, w: raiz.width, h: raiz.areaH })
        if (destinos.eh(zona)) { var c = destinos.centro(zona); return { x: c.x - 20, y: c.y, w: 40, h: 2 } }
        return { x: arrasto.fx - 20, y: arrasto.fy, w: 40, h: 2 } }
    function alvo2() { return metade ? parte(lado) : some(lado) }

    onZonaChanged: {
        var z = zona, meia = z === "par" || z === "cima" || z === "baixo"      // aqui as contas de cima (metade, outro) ainda sao as da zona anterior
        if (!meia && z !== "cheia") return
        escuro = jc ? .16 : .42; var uid = jc ? jc.u : zn.uid
        if (op <= 0) { p1.poe(jc ? { x: jc.px - 40, y: jc.py - 40, w: 80, h: 80 } : { x: arrasto.fx - 40, y: arrasto.fy - 40, w: 80, h: 80 }); op2 = 0 }
        if (meia) { var l = z === "baixo" ? "cima" : "baixo", fica = z === "par" ? 0 : raiz.outroDe(uid, z); if (l !== lado || op2 <= 0) { lado = l; if (op2 <= .05) p2.poe(some(l)) }
            if (z === "par") { nome = "Abrir divididos"; ic = deitada ? "vertical_split" : "horizontal_split"; sub = raiz.nomeApp(arrasto.grupo[0]) + " e " + raiz.nomeApp(arrasto.grupo[1]); vaga = false; quemFica = arrasto.grupo[1]; return }
            var sai = raiz.dividida ? (zona === "cima" ? raiz.a : raiz.b) : 0
            nome = raiz.nomeMetade(zona); ic = deitada ? (zona === "cima" ? "align_horizontal_left" : "align_horizontal_right") : zona === "cima" ? "vertical_align_top" : "vertical_align_bottom"
            sub = sai && sai !== uid ? (fica === sai ? "troca de lado com " : "no lugar de ") + raiz.nomeDe(sai) : ""
            vaga = !fica; quemFica = fica ? raiz.identDe(fica) : "" }
        else { nome = "Tela cheia"; ic = "fullscreen"; sub = raiz.dividida ? "os outros saem da tela" : "" }
    }
    FrameAnimation {
        running: zn.visible
        onTriggered: {
            var dt = Math.min(.05, frameTime), k = 1 - Math.pow(.0004, dt)   // rapido e macio (~90% em 0,3 s)
            if (arrasto.ativo || zn.jc) { p1.anda(zn.alvo(), k); p2.anda(zn.alvo2(), k) }      // soltou: as placas so se apagam, no lugar, enquanto o app cresce por cima
            zn.op = Math.max(0, Math.min(1, zn.op + dt * (zn.area ? 6 : -6))); zn.op2 = Math.max(0, Math.min(1, zn.op2 + dt * (zn.metade ? 5 : -7)))
        }
    }
    // arrastando um icone, atras fica o fundo do tema, fechado; com uma janela na mao, so escurece
    property bool comJan: false; onJcChanged: if (jc) comJan = true; else if (arrasto.ativo) comJan = false
    Rectangle { anchors.fill: parent; readonly property bool jan: zn.jc || (zn.comJan && !arrasto.ativo); color: jan ? "black" : Qt.rgba(raiz.barraCor.r, raiz.barraCor.g, raiz.barraCor.b, 1); opacity: jan ? zn.escuro * zn.op : zn.op }
    component Placa: Rectangle { property var l; x: l.x; y: l.y; width: Math.max(1, l.w); height: Math.max(1, l.h); radius: Math.min(22, height / 2, width / 2) }
    // quem fica do outro lado
    Placa { l: p2; opacity: zn.op2; color: Qt.alpha(raiz.painel, .72); border.width: 1; border.color: Qt.rgba(1, 1, 1, .28); clip: true
        Column { anchors.centerIn: parent; spacing: 10; visible: parent.height > 150 && parent.width > 170; opacity: Math.max(0, zn.op2 * 2 - 1)
            Bolinha { visible: !zn.vaga; ident: zn.quemFica; tam: 64; anchors.horizontalCenter: parent.horizontalCenter }
            Rectangle { visible: zn.vaga; width: 64; height: 64; radius: 32; color: "transparent"; border.width: 2; border.color: Qt.rgba(1, 1, 1, .5); anchors.horizontalCenter: parent.horizontalCenter; Icone { anchors.centerIn: parent; text: "add"; tam: 30 } }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 15; opacity: .85; text: zn.vaga ? "Escolha o outro app depois" : raiz.nomeApp(zn.quemFica) + " fica aqui" } } }
    // o lugar do app que esta no dedo
    Placa { l: p1; opacity: zn.op; color: Qt.alpha(raiz.realce, .26); border.width: 2; border.color: raiz.realce
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: Math.min(22, parent.height / 2 - height / 2); width: rt.width + 40; height: zn.sub ? 58 : 42; radius: height / 2; visible: parent.width > width && parent.height > height + 12; color: raiz.realce
            Row { id: rt; anchors.centerIn: parent; spacing: 9
                Icone { text: zn.ic; tam: 21; color: raiz.sobreRealce; anchors.verticalCenter: parent.verticalCenter }
                Column { anchors.verticalCenter: parent.verticalCenter; Txt { text: zn.nome; tam: 15; font.weight: Font.DemiBold; color: raiz.sobreRealce } Txt { visible: !!text; text: zn.sub; tam: 12.5; opacity: .8; color: raiz.sobreRealce } } } } }
    // a divisoria, no ponto exato em que ela vai ficar
    Rectangle { id: dv; readonly property bool pe: !zn.deitada; property real c: zn.corte; Behavior on c { enabled: zn.op2 > .1; NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
        opacity: zn.op2; width: pe ? 92 : 6; height: pe ? 6 : 92; radius: 3; color: "white"; x: pe ? (raiz.width - width) / 2 : c - 3; y: pe ? c - 3 : (raiz.areaH - height) / 2 }
}
