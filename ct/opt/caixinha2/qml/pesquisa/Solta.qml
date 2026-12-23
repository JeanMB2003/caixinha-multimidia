import QtQuick
import ".."
import "../pecas"
// a pesquisa por cima da tela inicial: a barra do proprio widget voa ate o topo e abre as sugestoes. Google ou YouTube
Item { id: o; property bool aberta: false; property string qual: "g"; property string aba: "tudo"; property string tipo: "musica"; property bool res: false; property bool semPressa: false
    property real v: aberta ? 1 : 0; property var de: null; Behavior on v { enabled: !o.semPressa; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
    anchors.fill: parent; visible: v > 0
    readonly property real larg: width - 48
    // item: de onde a barra sai. q: ja pesquisa isso
    function abre(item, q1, q, fala) { if (aberta && qual === q1 && !q) return br.campo.foca()
        qual = q1; res = false; mus.busca(""); pq.buscaVideos(""); br.texto = ""; raiz.central = false; raiz.gaveta = false
        if (item) { var a = item.mapToItem(raiz, 0, 0), b = item.mapToItem(raiz, item.width, item.height), h = b.y - a.y, w1 = b.x - a.x; de = { x: a.x, y: a.y, w: w1, h: h, r: Math.min(h / 2, 40) } } else de = { x: 24, y: -80, w: larg, h: 68, r: 34 }
        pq.sugere("", qual); aberta = true; if (q) busca(q); else if (fala) br.fala(); else br.campo.foca() }
    function fecha() { if (!aberta) return; aberta = false; br.para(); br.campo.larga() }
    function busca(q) { br.texto = q; br.campo.larga(); res = true; if (qual === "g") bw.pesquisa(q, aba, rg); else { if (tipo === "musica") { pq.lembraMusica(q); mus.busca(q) } else pq.buscaVideos(q) } }
    function troca(q1) { qual = q1; res = false; pq.sugere(br.texto, qual); br.campo.foca() }
    Connections { target: raiz; function onVersaoChanged() { if (o.aberta && !bw.mexendo) o.fecha() } function onGuardadosChanged() { if (raiz.guardados) o.fecha() } function onCentralChanged() { if (raiz.central) o.fecha() } function onGavetaChanged() { if (raiz.gaveta) o.fecha() } function onBandejaChanged() { if (raiz.bandeja) o.fecha() } }
    Connections { target: bw; function onEstadoChanged() { if (!bw.estado && o.qual === "g" && o.res) o.res = false } function onMexendoChanged() { if (!bw.mexendo && bw.uid && bw.dono === rg) { br.para(); if (br.ativo) br.campo.larga(); o.semPressa = true; o.aberta = false; o.semPressa = false } } }      // o site ja cobriu tudo
    Rectangle { anchors.fill: parent; color: Qt.alpha(raiz.barraCor, .9); opacity: o.v }
    MouseArea { anchors.fill: parent; onClicked: o.fecha(); onWheel: {} }
    Rectangle { id: fu; readonly property var a: o.de || ({ x: 24, y: 24, w: o.larg, h: 68, r: 34 }); function lp(p, q) { return p + (q - p) * o.v }
        x: lp(a.x, 24); y: lp(a.y, 24); width: lp(a.w, o.larg); height: lp(a.h, 68); radius: lp(a.r, 34); color: Qt.tint(raiz.painel, Qt.rgba(1, 1, 1, .08)); border.width: 1; border.color: Qt.rgba(1, 1, 1, .16); clip: true
        opacity: Math.min(1, o.v * 5)
        MouseArea { anchors.fill: parent }
        BarraPesq { id: br; width: parent.width; anchors.verticalCenter: parent.verticalCenter; sempreX: true; opacity: Math.max(0, o.v * 2 - 1); dica: o.qual === "g" ? "Pesquisar no Google" : "Pesquisar no YouTube"
            marca: Component { Item { Logo { anchors.centerIn: parent; qual: o.qual; tam: 36 } MouseArea { anchors.fill: parent; onClicked: o.troca(o.qual === "g" ? "y" : "g") } } }
            onEscreveu: s => { o.res = false; pq.sugere(s, o.qual) } onPronto: s => o.busca(s); onLimpou: o.fecha() } }
    Item { id: em; x: 24; width: o.larg; y: 106 + 24 * (1 - o.v); height: (raiz.teclado ? tecladoItem.y : o.height) - 106 - 14; opacity: Math.max(0, o.v * 2.5 - 1.5)
        Segmento { id: sg; height: 46; opcoes: o.qual === "g" ? [["tudo", "Tudo"], ["imagens", "Imagens"], ["noticias", "Notícias"], ["videos", "Vídeos"]] : [["musica", "Música"], ["video", "Vídeo"]]; valor: o.qual === "g" ? o.aba : o.tipo
            onMudou: v => { if (o.qual === "g") o.aba = v; else o.tipo = v; if (o.res) o.busca(br.texto) } }
        Sugestoes { visible: !o.res; y: 60; width: parent.width; height: parent.height - 60; links: o.qual === "g"; onBusca: q => o.busca(q); onAbriu: o.fecha(); onCompleta: q => { br.texto = q; pq.sugere(q, o.qual); br.campo.foca() } onGuarda: u => { lk.poe({ url: u }); raiz.avisa("Guardado no Links"); o.fecha() } }
        Videos { visible: o.res && o.qual === "y"; y: 60; width: parent.width; height: parent.height - 60; tipo: o.tipo; onAbriu: o.fecha() }
        Resultado { id: rg; visible: o.res && o.qual === "g"; vista: visible && o.visible; y: 60; width: parent.width; height: o.height - 106 - 60 - 14; onMostra: { o.semPressa = true; o.aberta = true; o.semPressa = false } } } }
