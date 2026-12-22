import QtQuick
// app levantado que segue o dedo. Quem recebe: a gaveta e a barra (lugares delas) ou a tela (Zonas.qml)
Item {
    id: a
    property bool ativo: false
    property bool voltando: false    // ja soltou: esta deslizando para o lugar
    property string ident
    property string de               // inicio, gaveta, pasta, barra, mais
    property string zona             // "" = dentro da gaveta/barra; cima, cheia, baixo, cancela, tira, barra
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
        bola.tam = d === "barra" || d === "mais" ? 46 : d === "inicio" ? 96 : 64
        gavetaItem.comeca()
        ativo = true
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
        if (y > H - (raiz.paisagem ? 140 : 180)) return podeTirar && x > W / 2 ? "tira" : "cancela"
        if (raiz.paisagem) return x < W * .28 ? "cima" : x > W * .72 ? "baixo" : "cheia"
        return y < 362 ? "cima" : y > 844 ? "baixo" : "cheia"
    }
    function solta() {
        var z = zona, id = ident
        if (!ativo || voltando) return
        if (z === "") { if (de === "barra") barra.solta(); else if (de === "gaveta" || de === "pasta") gavetaItem.solta(); else volta(); return }
        if (z === "cancela") return volta()
        if (z === "tira") { baixa(); barra.fixa(id, false); return }
        if (z === "barra") { gavetaItem.desfaz(); if (!barra.recebe(id)) volta(); return }
        gavetaItem.desfaz(); raiz.gaveta = false; raiz.mais = false
        abertura.nasceu(id, "", { x: fx - 40, y: fy - 40, w: 80, h: 80 }); baixa(); raiz.mostra(id, z)
    }
    // desistiu: desliza de volta ao lugar de onde saiu
    function volta() {
        if (!ativo) return
        var p = origem
        gavetaItem.desfaz()
        if (de === "gaveta") p = gavetaItem.centro(ident)
        if (de === "pasta" && !gavetaItem.pasta) p = gavetaItem.centro(gavetaItem.donoDe(ident))
        encaixa(p.x, p.y, de === "barra" || de === "mais" ? 46 : de === "inicio" ? 96 : 64, null)
    }
    function encaixa(x, y, tam, fim) {
        voltando = true; zona = ""; aoFim = fim
        ax.to = x; ay.to = y; at.to = tam
        desliza.restart()
    }
    function baixa() { zona = ""; voltando = false; ativo = false; barra.atualiza() }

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
        x: a.fx - width / 2; y: a.fy - height / 2
        scale: a.voltando ? 1 : 1.12; Behavior on scale { NumberAnimation { duration: 130 } }
        Behavior on tam { enabled: a.ativo && !a.voltando; NumberAnimation { duration: 130 } }
        Rectangle { z: -1; anchors.centerIn: parent; width: parent.width + 8; height: width; radius: width / 2; color: Qt.rgba(1, 1, 1, .7); visible: a.zona !== "" }
    }
}
