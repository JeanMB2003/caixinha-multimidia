import QtQuick
// app levantado que segue o dedo. Quem recebe: a gaveta e a barra (lugares delas) ou a tela (Zonas.qml)
Item {
    id: a
    property bool ativo: false
    property bool voltando: false    // ja soltou: esta deslizando para o lugar
    property string ident
    property string de               // inicio, gaveta, pasta, barra, mais, mini (logo na miniatura da barra)
    readonly property bool separa: ativo && de === "mini"      // sai do par: quem estava junto nao vem
    property string zona             // "" = dentro da gaveta/barra; cima, cheia, baixo, barra, ou um destino de Destinos.qml (cancela, min, tira)
    property real dx; property real dy   // onde o dedo pegou, contado do centro do icone
    property real fx; property real fy   // centro do icone
    property point origem
    property var aoFim: null
    readonly property bool podeTirar: ativo && de === "barra" && barra.fixos.indexOf(ident) >= 0
    anchors.fill: parent

    function levanta(id, d, px, py, ox, oy) {
        if (desliza.running) desliza.complete()
        menuApp.aberto = false
        ident = id; de = d; zona = ""; voltando = false; aoFim = null
        origem = Qt.point(ox, oy); dx = px - ox; dy = py - oy; fx = ox; fy = oy
        bola.tam = d === "barra" || d === "mais" ? 46 : d === "inicio" ? 96 : d === "mini" ? 26 : 64
        gavetaItem.comeca(); destinos.prepara(id)
        apaga = 1; ativo = true
    }
    function leva(x, y) {
        if (!ativo || voltando) return
        fx = x - dx; fy = y - dy
        if ((de === "gaveta" || de === "pasta") && gavetaItem.leva(x, y)) { zona = ""; barra.espaco = -1; return }
        if (de === "barra" && barra.leva(x, y)) { zona = ""; return }
        if (de === "barra") raiz.gaveta = false   // sem ela na frente, Cancelar e Desafixar cabem cada um do seu lado
        bola.tam = 64
        zona = zonaDe(x, y)
        barra.abreEspaco(zona === "barra" ? x : -1)
    }
    function zonaDe(x, y) {
        var H = raiz.height, W = raiz.width
        if (y > H - 78 && de !== "barra") return "barra"
        if (y > destinos.topo - 14) return destinos.qual(x)
        // com a tela ja dividida quem manda e a divisoria de verdade; em cima dela, o app toma a tela toda
        if (raiz.dividida) { var c = raiz.corte, p = raiz.paisagem ? x : y; return p < c - 64 ? "cima" : p > c + 64 ? "baixo" : "cheia" }
        if (raiz.paisagem) return x < W * .28 ? "cima" : x > W * .72 ? "baixo" : "cheia"
        return y < H * .283 ? "cima" : y > H * .66 ? "baixo" : "cheia"
    }
    function solta() {
        var z = zona, id = ident
        if (!ativo || voltando) return
        if (z === "") { if (de === "barra") barra.solta(); else if (de === "gaveta" || de === "pasta") gavetaItem.solta(); else volta(); return }
        if (z === "cancela") return volta()
        if (z === "tira") { if (raiz.aberto(id)) volta(); else somer.restart(); aoFim = () => barra.fixa(id, false); return }
        if (de === "mini" && raiz.par.indexOf(raiz.uidDe(id)) >= 0) raiz.par = []
        if (z === "min") { gavetaItem.desfaz(); raiz.gaveta = false; raiz.mais = false
            if (raiz.visivel(id)) { var so = de === "mini" && raiz.dividida; volta(); if (so) raiz.tiraDaTela(raiz.uidDe(id)); else raiz.minimiza(raiz.uidDe(id)) } else { abertura.nasceu(id, "", { x: bola.x, y: bola.y, w: bola.width, h: bola.height }); baixa(); raiz.abreMinimizado(id) }
            return }
        if (z === "barra") { gavetaItem.desfaz(); if (!barra.recebe(id)) volta(); return }
        gavetaItem.desfaz(); raiz.gaveta = false; raiz.mais = false
        // a folha do app comeca exatamente na previa que ja estava na tela
        abertura.nasceu(id, "", z === "cheia" ? { x: fx - 40, y: fy - 40, w: 80, h: 80 } : zonas.previa()); baixa()
        if (z === "cheia" && raiz.par.indexOf(raiz.uidDe(id)) >= 0) raiz.par = []
        raiz.mostra(id, z)
    }
    // desistiu: desliza de volta ao lugar de onde saiu
    function volta() {
        if (!ativo) return
        var p = origem
        gavetaItem.desfaz()
        if (de === "gaveta") p = gavetaItem.centro(ident)
        if (de === "pasta" && !gavetaItem.pasta) p = gavetaItem.centro(gavetaItem.donoDe(ident))
        if (de === "mini") { var c = barra.centro(ident); p = Qt.point(c.x, c.y) }      // a miniatura ja sumiu
        encaixa(p.x, p.y, de === "mini" || de === "barra" || de === "mais" ? 46 : de === "inicio" ? 96 : 64, null)
    }
    function encaixa(x, y, tam, fim) {
        voltando = true; zona = ""; aoFim = fim
        ax.to = x; ay.to = y; at.to = tam
        desliza.restart()
    }
    function baixa() { zona = ""; voltando = false; ativo = false; barra.atualiza() }

    // desafixado: o icone encolhe e some ali mesmo
    property real apaga: 1
    NumberAnimation { id: somer; target: a; property: "apaga"; to: 0; duration: 210; easing.type: Easing.InCubic; onStarted: a.voltando = true; onFinished: { var f = a.aoFim; a.aoFim = null; a.baixa(); if (f) f() } }
    // perto de um destino o icone e puxado para ele
    readonly property bool preso: ativo && !voltando && destinos.eh(zona)
    property real ima: preso ? 1 : 0; Behavior on ima { NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
    property point imaEm: Qt.point(0, 0)
    onZonaChanged: if (destinos.eh(zona)) imaEm = destinos.centro(zona)
    Behavior on imaEm { enabled: a.ima > .5; PropertyAnimation { duration: 160; easing.type: Easing.OutCubic } }

    ParallelAnimation {
        id: desliza
        NumberAnimation { id: ax; target: a; property: "fx"; duration: 220; easing.type: Easing.OutCubic }
        NumberAnimation { id: ay; target: a; property: "fy"; duration: 220; easing.type: Easing.OutCubic }
        NumberAnimation { id: at; target: bola; property: "tam"; duration: 220; easing.type: Easing.OutCubic }
        onFinished: { var f = a.aoFim; a.aoFim = null; if (f) f(); a.baixa() }
    }
    Bolinha {
        id: bola
        visible: a.ativo; ident: a.ident
        x: a.fx + (a.imaEm.x - a.fx) * a.ima * .8 - width / 2; y: a.fy + (a.imaEm.y - a.fy) * a.ima * .8 - height / 2
        scale: (a.voltando ? 1 : a.preso ? .86 : 1.12) * a.apaga; opacity: a.apaga; Behavior on scale { enabled: !somer.running; NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
        Behavior on tam { enabled: a.ativo && !a.voltando; NumberAnimation { duration: 130 } }
        Rectangle { z: -1; anchors.centerIn: parent; width: parent.width + 8; height: width; radius: width / 2; color: Qt.rgba(1, 1, 1, .7); visible: a.zona !== "" }
    }
}
