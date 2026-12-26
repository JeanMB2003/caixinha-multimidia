import QtQuick
import "monitores/monitores.js" as Mon
// app levantado que segue o dedo. Quem recebe: a gaveta e a barra (lugares delas) ou a tela (Zonas.qml)
Item {
    id: a
    property bool ativo: false
    property bool voltando: false    // ja soltou: esta deslizando para o lugar
    property string ident
    property string de               // inicio, gaveta, pasta, barra, mais, mini (logo na miniatura da barra), outro (veio do outro monitor)
    readonly property bool separa: ativo && de === "mini"      // sai do par: quem estava junto nao vem
    // dois apps guardados juntos, levados pelo icone deles na barra: vao os dois, e onde largar abre dividido
    property var grupo: []; property var grupoU: []; property real grupoC: .5; readonly property bool ehGrupo: grupo.length === 2
    property string zona             // par (o grupo na tela), "" = dentro da gaveta/barra; cima, cheia, baixo, barra, ou um destino de Destinos.qml (cancela, min, tira)
    property real dx; property real dy   // onde o dedo pegou, contado do centro do icone
    property real fx; property real fy   // centro do icone
    property point origem
    property var aoFim: null
    readonly property bool podeTirar: ativo && de === "barra" && barra.fixos.indexOf(ident) >= 0
    anchors.fill: parent

    // -- de um monitor para o outro. O toque continua sendo de onde o app foi pego; enquanto o ponteiro esta no outro, quem mostra
    // o icone, os lugares e os destinos e o arrasto de la, com as regras de la
    property var outro: null         // o arrasto da tela onde o ponteiro esta agora, quando nao e esta. Com varias, troca de uma para a outra
    property var veioDe: null        // de "outro": o arrasto de onde ele foi pego
    readonly property var aqui: raiz.meu
    property bool la: false          // o app pego aqui esta sendo levado pelo outro
    property bool desistiu: false    // veio do outro e nao ficou: volta para la
    readonly property bool orfao: ativo && de === "outro" && !veioDe
    onOrfaoChanged: if (orfao) devolve()      // o monitor de onde ele veio foi tirado
    // aberto no outro monitor: aqui da para trazer sem abrir
    function abertoLa(id) { return de === "outro" && raiz.acha(id) >= 0 && raiz.noOutro(id) && raiz.podeLa(id) && raiz.casa.aberto(id) }
    // na tela, em qualquer um dos monitores. Trazido do outro, onde esta aberto: ai e "Trazer minimizado"
    function daParaGuardar(id) { return !ehGrupo && raiz.casa.visivel(id) && !(de === "outro" && raiz.noOutro(id)) }
    function atravessa(x, y) {
        if (de === "outro" || ident.startsWith("pasta:")) return false
        var gx = x + aqui.x, gy = y + aqui.y, m = Mon.monitorEm(raiz.mons, gx, gy), o = m && m.n !== raiz.num ? raiz.casa.telas[m.n].arrasto : outro
        if (la && o !== outro) { if (outro) outro.devolve(); la = false }
        outro = o
        if (m ? m.n === raiz.num : !la) { if (la) { la = false; if (o) o.devolve() } return false }
        if (!la) {
            if (de === "gaveta" || de === "pasta") gavetaItem.leva(x, y)
            if (de === "barra") { barra.fora = true; barra.ordem = barra.itens; raiz.gaveta = false }
            zona = ""; barra.espaco = -1; la = true
            o.recebe(ident, gx - o.aqui.x, gy - o.aqui.y, dx, dy, a) }
        fx = Math.max(0, Math.min(raiz.width, x - dx)); fy = Math.max(0, Math.min(raiz.height, y - dy))      // se desistir, ele volta desta beirada
        o.leva(gx - o.aqui.x, gy - o.aqui.y)
        return true
    }
    function recebe(id, px, py, ddx, ddy, dele) { raiz.fechaPaineis(); veioDe = dele; levanta(id, "outro", px, py, px - ddx, py - ddy) }
    function devolve() { gavetaItem.desfaz(); zona = ""; barra.espaco = -1; baixa() }
    function soltaLa() {
        var o = outro; la = false
        if (!o || !o.ativo) return volta()
        if (de === "mini" && o.zona !== "cancela" && o.zona !== "barra" && raiz.par.indexOf(raiz.uidDe(ident)) >= 0) raiz.par = []
        o.solta(); if (o.desistiu) return volta()
        gavetaItem.desfaz(); raiz.gaveta = false; raiz.mais = false; baixa()
    }

    function levanta(id, d, px, py, ox, oy) {
        if (desliza.running) desliza.complete()
        if (somer.running) somer.complete()
        la = false; desistiu = false
        menuApp.aberto = false
        ident = id; de = d; zona = ""; voltando = false; aoFim = null
        var g = d === "barra" && barra.par[0] === id ? raiz.par : []; if (d === "outro") { grupo = veioDe.grupo; grupoU = veioDe.grupoU; grupoC = veioDe.grupoC } else { grupo = g.length ? barra.par : []; grupoU = barra.par.map(i => raiz.uidDe(i)); grupoC = raiz.corteDoParEm }
        origem = Qt.point(ox, oy); dx = px - ox; dy = py - oy; fx = ox; fy = oy
        bola.tam = d === "barra" || d === "mais" ? 46 : d === "inicio" ? 96 : d === "mini" ? 26 : 64
        gavetaItem.comeca(); destinos.prepara(id)
        apaga = 1; ativo = true
    }
    function leva(x, y) {
        if (!ativo || voltando || atravessa(x, y)) return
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
        if (ehGrupo && y > H - 78) return "min"      // na barra de outro monitor: os dois ficam guardados la
        if (y > H - 78 && de !== "barra") return "barra"
        if (y > destinos.topo - 14) return destinos.qual(x)
        if (ehGrupo) return "par"
        if (!raiz.podeAqui(ident)) return "cheia"
        // com a tela ja dividida quem manda e a divisoria de verdade; em cima dela, o app toma a tela toda
        if (raiz.dividida) { var c = raiz.corte, p = raiz.paisagem ? x : y; return p < c - 64 ? "cima" : p > c + 64 ? "baixo" : "cheia" }
        if (raiz.paisagem) return x < W * .28 ? "cima" : x > W * .72 ? "baixo" : "cheia"
        return y < H * .283 ? "cima" : y > H * .66 ? "baixo" : "cheia"
    }
    function solta() {
        var z = zona, id = ident
        if (!ativo || voltando) return
        if (la) return soltaLa()
        if (z === "") { if (de === "barra") barra.solta(); else if (de === "gaveta" || de === "pasta") gavetaItem.solta(); else volta(); return }
        if (z === "cancela") return volta()
        if (z === "tira") { if (raiz.aberto(id)) volta(); else somer.restart(); aoFim = () => barra.fixa(id, false); return }
        if (de === "mini" && raiz.par.indexOf(raiz.uidDe(id)) >= 0) raiz.par = []
        if (ehGrupo) { if (!grupo.every(i => raiz.podeAqui(i))) { raiz.avisa("Esses dois só abrem juntos na Caixinha"); return volta() }
            var us = grupoU, c = grupoC, p = z === "par" ? Qt.point(fx, fy) : null; baixa(); return raiz.trazPar(us, c, p) }
        if (z === "min") { gavetaItem.desfaz(); raiz.gaveta = false; raiz.mais = false
            if (daParaGuardar(id)) { var so = de === "mini" && raiz.dividida; volta(); if (so) raiz.tiraDaTela(raiz.uidDe(id)); else raiz.minimiza(raiz.uidDe(id)) } else if (abertoLa(id)) { baixa(); raiz.trazMinimizado(id) } else { abertura.nasceu(id, "", { x: bola.x, y: bola.y, w: bola.width, h: bola.height }); baixa(); raiz.abreMinimizado(id) }
            return }
        if (z === "barra") { gavetaItem.desfaz(); if (!barra.recebe(id)) volta(); return }
        gavetaItem.desfaz(); raiz.gaveta = false; raiz.mais = false
        // a folha do app comeca exatamente na previa que ja estava na tela
        abertura.nasceu(id, "", z === "cheia" ? { x: fx - 40, y: fy - 40, w: 80, h: 80 } : zonas.previa()); baixa()
        if (z === "cheia" && raiz.par.indexOf(raiz.uidDe(id)) >= 0) raiz.par = []
        // largado aqui, estando aberto no outro monitor: vem para ca
        if (raiz.mons.length > 1 && raiz.noOutro(id) && raiz.acha(id) >= 0 && raiz.podeLa(id)) return raiz.traz1(id, z)
        raiz.mostra(id, z)
    }
    // desistiu: desliza de volta ao lugar de onde saiu
    function volta() {
        if (!ativo) return
        if (la) { la = false; if (outro) outro.devolve() }
        var p = origem
        gavetaItem.desfaz()
        if (de === "outro") { desistiu = true; aoFim = null; somer.restart(); return }      // some aqui e volta ao lugar la
        if (de === "gaveta") p = gavetaItem.centro(ident)
        if (de === "pasta" && !gavetaItem.pasta) p = gavetaItem.centro(gavetaItem.donoDe(ident))
        if (de === "mini") { var c = barra.poucoDe(ident); return encaixa(c.x, c.y, c.tam, null) }      // a miniatura ja sumiu: volta para o lugar dele na barra
        if (de === "barra") p.x = barra.xDe(Math.max(0, barra.itens.indexOf(ident)))
        encaixa(p.x, p.y, de === "barra" || de === "mais" ? 46 : de === "inicio" ? 96 : 64, null)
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
    Item {
        id: bola; property real tam: 46; width: tam; height: tam
        visible: a.ativo && !a.la
        Bolinha { visible: !a.ehGrupo; ident: a.ident; tam: bola.tam }
        // os dois do grupo, na mesma arrumacao do icone da barra
        Bolinha { visible: a.ehGrupo; ident: a.grupo[0] || ""; tam: bola.tam * 33 / 46; x: -bola.tam * 4 / 46 } Bolinha { visible: a.ehGrupo; ident: a.grupo[1] || ""; tam: bola.tam * 33 / 46; x: bola.tam * 17 / 46; y: bola.tam * 13 / 46 }
        x: a.fx + (a.imaEm.x - a.fx) * a.ima * .8 - width / 2; y: a.fy + (a.imaEm.y - a.fy) * a.ima * .8 - height / 2
        scale: (a.voltando ? 1 : a.preso ? .86 : 1.12) * a.apaga; opacity: a.apaga; Behavior on scale { enabled: !somer.running; NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
        Behavior on tam { enabled: a.ativo && !a.voltando; NumberAnimation { duration: 130 } }
        Rectangle { z: -1; anchors.centerIn: parent; width: parent.width + 8; height: width; radius: width / 2; color: Qt.rgba(1, 1, 1, .7); visible: a.zona !== "" && !a.ehGrupo }
    }
}
