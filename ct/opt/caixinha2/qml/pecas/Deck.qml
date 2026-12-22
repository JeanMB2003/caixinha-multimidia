import QtQuick
import ".."
import "Empacota.js" as E
// grade de quadros de tamanhos livres (Links, Casa e deck). Segurar arruma: arrasta para trocar de lugar, os outros abrem caminho.
// itens = [{id, w, h, ...}]. "paginado": tantas linhas quantas couberem, o resto vai para a pagina do lado
Item { id: dk
    property var itens: []
    property int cols: 4
    property real alvo: 120            // altura boa de uma linha
    property real vao: 10
    property bool paginado: true
    property bool editando: false
    property bool puxa: false          // editando, o canto de baixo muda o tamanho e o quadro anda sem precisar segurar
    property bool podeMais: true       // editando, mostra o "+"
    property string marcado
    property Component peca            // recebe "dado" e, se tiver, "apertado"
    property var solta: d => false     // quadros que cuidam do proprio toque (camera, player)
    signal tocou(var d)
    signal segurou(var d)
    signal tirou(var d)
    signal mudou(var lista)
    signal novo()

    property int pag: 0
    readonly property int paginas: arr.paginas
    readonly property real passo: (width + vao) / cols
    readonly property real rodape: paginas > 1 ? 30 : 0
    readonly property int lins: paginado ? Math.max(1, Math.floor((height - 30 + vao) / (alvo + vao))) : 0
    readonly property real cel: paginado ? Math.min(alvo * 1.3, (height - 30 + vao) / lins - vao) : alvo
    property string leva
    property var ordem: []
    property real dx; property real dy
    property string puxado; property real pw; property real ph; property var preso: ({})
    readonly property var lista: leva || puxado ? ordem : itens
    readonly property bool temMais: editando && podeMais
    readonly property var arr: E.arruma(temMais ? lista.concat([{ id: "+" }]) : lista, cols, lins)
    readonly property var por: { var m = {}; for (var i of itens) m[i.id] = i; return m }
    implicitHeight: paginado ? 300 : Math.max(0, arr.lins * (cel + vao) - vao)

    // so nasce quem chegou e sai quem saiu: trocar de lugar nao recria nada
    ListModel { id: postos }
    readonly property string quem: itens.map(i => i.id).concat(temMais ? ["+"] : []).join("\n")
    onQuemChanged: casa()
    Component.onCompleted: casa()
    function casa() { var l = quem ? quem.split("\n") : [], tem = {}
        for (var i = postos.count - 1; i >= 0; i--) { var k = postos.get(i).ident; if (l.indexOf(k) < 0) postos.remove(i); else tem[k] = 1 }
        for (var q of l) if (!tem[q]) postos.append({ ident: q }) }
    onPaginasChanged: if (pag >= paginas) vai(paginas - 1)
    onWidthChanged: { desliza.stop(); fl.contentX = pag * (width + vao) }
    function vai(p) { pag = Math.max(0, Math.min(paginas - 1, p)); desliza.to = pag * (width + vao); desliza.restart() }
    NumberAnimation { id: desliza; target: fl; property: "contentX"; duration: 260; easing.type: Easing.OutCubic }

    // -- tamanho: segue o dedo; por baixo a grade ja mostra onde vai ficar
    function pegaCanto(it) { ordem = itens.slice(); pw = it.width; ph = it.height; preso = { x: it.x, y: it.y, w: it.width, h: it.height }; puxado = it.ident }
    function estica(ax, ay) { pw = Math.max(60, Math.min(preso.w + ax, width)); ph = Math.max(50, preso.h + ay)
        var w = Math.max(1, Math.min(cols, Math.round((pw + vao) / passo))), h = Math.max(1, Math.min(lins || 3, 3, Math.round((ph + vao) / (cel + vao)))), i = ordem.find(x => x.id === puxado)
        if (i && ((i.w || 1) !== w || (i.h || 1) !== h)) ordem = ordem.map(x => x.id === puxado ? Object.assign({}, x, { w: w, h: h }) : x) }
    function soltaCanto() { var o = ordem; if (JSON.stringify(o) !== JSON.stringify(itens)) mudou(o); puxado = "" }
    function comeca(id, x, y) { ordem = itens.slice(); dx = x; dy = y; leva = id }
    property string ultimo
    function move(x, y) {
        dx = x; dy = y; var a = arr.pos[leva]; if (!a) return
        var mx = x + (a.w * passo - vao) / 2, my = y + (a.h * (cel + vao) - vao) / 2, p = Math.floor(mx / (width + vao)), c = Math.floor((mx - p * (width + vao)) / passo), l = Math.floor(my / (cel + vao)), em = ""
        for (var k in arr.pos) { var q = arr.pos[k]; if (k !== leva && q.p === p && c >= q.c && c < q.c + q.w && l >= q.l && l < q.l + q.h) em = k }
        if (em === ultimo) return; ultimo = em; if (!em) return
        var eu = ordem.find(i => i.id === leva), de = ordem.indexOf(eu), o = ordem.filter(i => i !== eu), n = em === "+" ? o.length : o.findIndex(i => i.id === em)
        if (em !== "+" && ordem.findIndex(i => i.id === em) > de) n++
        o.splice(n, 0, eu); ordem = o }
    function acaba() { var o = ordem; ultimo = ""; if (JSON.stringify(o) !== JSON.stringify(itens)) mudou(o); leva = "" }
    Timer { running: !!dk.leva && dk.paginado; interval: 700; repeat: true; onTriggered: { var a = dk.arr.pos[dk.leva], x = dk.dx - fl.contentX; if (!a) return; if (x < -24 && dk.pag > 0) { dk.dx -= dk.width + dk.vao; dk.vai(dk.pag - 1) } else if (x + a.w * dk.passo > dk.width + 34 && dk.pag < dk.paginas - 1) { dk.dx += dk.width + dk.vao; dk.vai(dk.pag + 1) } } }

    Flickable { id: fl; width: dk.width; height: dk.paginado ? dk.height - dk.rodape : dk.implicitHeight; clip: dk.paginado && dk.paginas > 1; contentWidth: dk.paginas * (dk.width + dk.vao) - dk.vao; contentHeight: height
        interactive: dk.paginado && dk.paginas > 1 && !dk.leva; boundsBehavior: Flickable.StopAtBounds; flickableDirection: Flickable.HorizontalFlick
        onDragStarted: desliza.stop()
        onDragEnded: { var v = horizontalVelocity, alvo = contentX / (width + dk.vao); cancelFlick(); dk.vai(Math.abs(v) > 350 ? (v > 0 ? Math.ceil(alvo) : Math.floor(alvo)) : Math.round(alvo)) }
        Rectangle { readonly property var l: dk.arr.pos[dk.puxado || dk.leva]; visible: dk.puxa && !!l; radius: 18; color: "transparent"; border.width: 2; border.color: Qt.rgba(1, 1, 1, .45)
            x: l ? l.p * (dk.width + dk.vao) + l.c * dk.passo : 0; y: l ? l.l * (dk.cel + dk.vao) : 0; width: l ? l.w * dk.passo - dk.vao : 0; height: l ? l.h * (dk.cel + dk.vao) - dk.vao : 0 }
        Repeater { model: postos
            Item { id: it; required property string ident; readonly property var d: dk.por[ident] || ({}); readonly property var l: dk.arr.pos[ident] || ({ p: 0, c: 0, l: 0, w: 1, h: 1 }); readonly property bool levado: dk.leva === ident; readonly property bool cresce: dk.puxado === ident
                x: cresce ? dk.preso.x : levado ? dk.dx : l.p * (dk.width + dk.vao) + l.c * dk.passo; y: cresce ? dk.preso.y : levado ? dk.dy : l.l * (dk.cel + dk.vao); width: cresce ? dk.pw : l.w * dk.passo - dk.vao; height: cresce ? dk.ph : l.h * (dk.cel + dk.vao) - dk.vao; z: levado || cresce ? 9 : 0
                Behavior on width { enabled: dk.editando && !it.cresce; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } } Behavior on height { enabled: dk.editando && !it.cresce; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                Behavior on x { enabled: dk.editando && !it.levado && !it.cresce; NumberAnimation { duration: 200; easing.type: Easing.OutCubic } } Behavior on y { enabled: dk.editando && !it.levado && !it.cresce; NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
                scale: levado ? 1.05 : 1; Behavior on scale { NumberAnimation { duration: 130 } }
                Loader { anchors.fill: parent; visible: it.ident !== "+"; sourceComponent: it.ident === "+" ? null : dk.peca; onLoaded: { item.dado = Qt.binding(() => it.d); if ("apertado" in item) item.apertado = Qt.binding(() => ma.pressed && !dk.editando) } }
                Rectangle { visible: it.ident === "+"; anchors.fill: parent; radius: 18; color: ma.pressed ? Qt.rgba(1, 1, 1, .16) : Qt.rgba(1, 1, 1, .05); border.width: 1; border.color: Qt.rgba(1, 1, 1, .3); Icone { anchors.centerIn: parent; text: "add"; tam: 30; opacity: .8 } }
                Rectangle { visible: dk.editando && dk.marcado === it.ident; anchors.fill: parent; radius: 18; color: "transparent"; border.width: 3; border.color: raiz.realce }
                MouseArea { id: ma; anchors.fill: parent; enabled: dk.editando || !dk.solta(it.d); pressAndHoldInterval: dk.editando ? 200 : 450; preventStealing: it.levado || dk.puxa && dk.editando; property real ox; property real oy; property bool foi: false
                    onPressed: e => { ox = e.x; oy = e.y; foi = false }
                    onPressAndHold: { foi = true; if (it.ident === "+") return; if (!dk.editando) dk.segurou(it.d); if (dk.editando) dk.comeca(it.ident, it.x, it.y) }
                    onPositionChanged: e => { if (!it.levado && dk.puxa && dk.editando && !foi && it.ident !== "+" && Math.abs(e.x - ox) + Math.abs(e.y - oy) > 12) { foi = true; dk.comeca(it.ident, it.x, it.y) } if (!it.levado) return; var q = mapToItem(fl.contentItem, e.x, e.y); dk.move(q.x - ox, q.y - oy) }
                    onReleased: if (it.levado) dk.acaba()
                    onCanceled: if (it.levado) dk.acaba()
                    onClicked: if (!foi) { if (it.ident === "+") dk.novo(); else dk.tocou(it.d) } }
                MouseArea { visible: dk.puxa && dk.editando && it.ident !== "+" && !it.levado; width: 46; height: 46; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: -8; preventStealing: true; cursorShape: Qt.SizeFDiagCursor; property point p0
                    onPressed: e => { p0 = mapToItem(fl.contentItem, e.x, e.y); dk.pegaCanto(it) } onPositionChanged: e => { if (!it.cresce) return; var q = mapToItem(fl.contentItem, e.x, e.y); dk.estica(q.x - p0.x, q.y - p0.y) } onReleased: dk.soltaCanto(); onCanceled: dk.soltaCanto()
                    Item { x: 15; y: 15; width: 17; height: 17; clip: true; Rectangle { x: -21; y: -21; width: 38; height: 38; radius: 14; color: "transparent"; border.width: 4; border.color: "white" } } }
                Rectangle { visible: dk.editando && it.ident !== "+" && !it.levado; anchors.right: parent.right; anchors.rightMargin: 5; y: 5; width: 28; height: 28; radius: 14; color: "white"; Icone { anchors.centerIn: parent; text: "close"; tam: 18; color: "#1D1620" } MouseArea { anchors.fill: parent; anchors.margins: -6; onClicked: dk.tirou(it.d) } } } } }
    WheelHandler { enabled: dk.paginado && dk.paginas > 1; onWheel: e => { if (gira.running) return; var y = e.angleDelta.y || -e.angleDelta.x; if (Math.abs(y) < 15) return; gira.start(); dk.vai(dk.pag + (y < 0 ? 1 : -1)) } }
    Timer { id: gira; interval: 280 }
    Row { visible: dk.rodape > 0; anchors.horizontalCenter: parent.horizontalCenter; y: dk.height - 20; spacing: 8
        Repeater { model: dk.paginas; Rectangle { required property int index; width: dk.pag === index ? 22 : 8; height: 8; radius: 4; color: "white"; opacity: dk.pag === index ? 1 : .4; Behavior on width { NumberAnimation { duration: 160 } } MouseArea { anchors.fill: parent; anchors.margins: -9; onClicked: dk.vai(parent.index) } } } }
}
