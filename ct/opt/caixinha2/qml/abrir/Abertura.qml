import QtQuick
import ".."
import "Efeitos.js" as E
// A folha que sai do icone, da barra ou da gaveta e cobre a tela enquanto o app abre; na volta, o caminho inverso.
// cresce -> espera (app carregando) -> some (app aparece)      cobre -> volta (guardar ou fechar)
Item {
    id: ab
    property string fase: ""
    property string ident
    property string efeito: "cresce"
    property var c: ({ de: "ini", r: { x: 0, y: 0, w: 1, h: 1 }, br: null, gr: null })
    property real t: 0
    property real cobre: 1
    property color cor
    property var jan: null             // o proprio app (Janela), quando ele ja tem imagem: e ele que encolhe e cresce, no lugar da folha com o icone
    property var aoFim: null           // a janela que fechou so pode sumir depois da animacao
    readonly property bool vira: efeito === "vira" && c.de !== "ini"
    readonly property bool abrindo: fase === "cresce" || fase === "espera" || fase === "some"
    // abrindo, a mesma folha do efeito "vira"; nos outros e na volta, do icone ate a tela
    readonly property var fj: { if (!jan) return null; if (vira && abrindo) return Object.assign({ q: q.q }, q.f); var p = E.S(t / E.DUR[c.de][efeito]); return Object.assign({ q: E.canto(c.r.w / 2, p, raiz.canto) }, E.entre(c.r, { x: 0, y: 0, w: width, h: height }, p)) }
    readonly property real menor: fj ? Math.min(fj.w, fj.h) : 0
    readonly property real mostraIm: Math.max(0, Math.min(1, (menor - c.r.w * 1.05) / 90))      // a imagem so entra quando a folha passa do icone
    readonly property color fundo: Qt.rgba(raiz.painel.r, raiz.painel.g, raiz.painel.b, 1)
    readonly property color nasceCor: vira && c.de === "bar" && abrindo ? Qt.rgba(raiz.barraCor.r, raiz.barraCor.g, raiz.barraCor.b, 1) : fundo      // saindo da barra, a folha comeca na cor dela
    function tinge(k) { var a = nasceCor, b = cor; return Qt.rgba(a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k, 1) }
    property var pend: null            // o que fazer quando a tela estiver coberta
    property var nas: null             // de onde veio o ultimo toque
    property var origens: ({})
    readonly property bool ativa: fase !== ""
    readonly property bool indo: fase === "cresce" || fase === "espera"
    readonly property bool daGaveta: fase === "cresce" && c.de === "gav"
    readonly property var q: ativa ? E.quadro(efeito, t, c, width, height) : E.PARADO
    visible: ativa

    function esconde(id, de) { return ativa && fase !== "some" && ident === id && c.de === de }
    function fuga(x, y) { return E.fuga(efeito, t, x - c.r.x - c.r.w / 2, y - c.r.y - c.r.h / 2) }
    // chamado por quem recebe o toque, logo antes de abrir
    function nasce(id, item, de) {
        var p = item.mapToItem(raiz, 0, 0)
        nas = { ident: id, em: Date.now(), pag: inicioItem.pagina, de: de === "barra" || de === "mais" || de === "mini" ? "bar" : de === "gaveta" || de === "pasta" ? "gav" : "ini", r: { x: p.x, y: p.y, w: item.width, h: item.height } } }
    // aberto pelo menu do app ou largado na tela: nao houve toque no icone, entao o lugar vem pronto
    // de "" = largado na tela: ali nao ha icone nenhum, entao na volta (pag -1) ele vai para a barra
    function nasceu(id, de, r) { nas = { ident: id, em: Date.now(), pag: de ? inicioItem.pagina : -1, de: de === "barra" || de === "mais" || de === "mini" ? "bar" : de === "gaveta" || de === "pasta" ? "gav" : "ini", r: r } }
    function deOnde(id) { var o = nas && nas.ident === id && Date.now() - nas.em < 800 ? nas : daBarra(id); nas = null; return o }
    function daBarra(id) { var p = raiz.barraItem.centro(id); return { de: "bar", pag: -1, r: { x: p.x - 23, y: p.y - 25, w: 46, h: 46 } } }
    function prepara(id, o) {
        var a = raiz.app(id)
        ident = id; efeito = E.certo(o.de, aj.v["ef_" + o.de]); cor = aj.v.ef_fundo === "tema" || !a || !a.cor ? raiz.painel : a.cor
        c = { de: o.de, r: o.r, br: E.pedacoBarra(raiz.width, raiz.height, o.r.x + o.r.w / 2), gr: { x: gavetaItem.x, y: gavetaItem.base - gavetaItem.height, w: gavetaItem.width, h: gavetaItem.height } } }
    function corre(de, ate, vel) { anima.stop(); anima.from = de; anima.to = ate; anima.duration = Math.max(1, Math.abs(ate - de) / vel); anima.start() }

    function quadroDe(de, ef) { return !!E.DUR[de][ef] }
    function pausa(k) { anima.stop(); t = E.DUR[c.de][efeito] * k }      // so para as provas: um instante parado
    // f = pronto para mostrar assim que cobrir; null = ainda vai chegar (depois)
    function abre(id, f) {
        larga()
        var o = deOnde(id)
        origens[id] = o; pend = f; jan = f ? raiz.janelaDe(id) : null; if (jan) jan.prepara(raiz.width, raiz.areaH)
        t = 0; prepara(id, o); cobre = 1; fase = "cresce"; corre(0, E.DUR[c.de][efeito], 1); limite.restart() }
    function depois(f) { pend = f; if (fase === "espera") solta() }
    function solta() { if (!pend) return; var f = pend; pend = null; socorro.restart(); f() }
    function mostrou(id) { if (fase === "espera" && id === ident) { fase = "some"; opa.to = 0; opa.duration = 190; opa.restart() } }
    // guardar: a folha cobre o app, quem chamou tira ele da tela, e ela volta para o icone
    function volta(id, f) {
        if (fase === "cobre" && ident === id) return
        larga()
        var o = origens[id]
        if (!o || o.de !== "ini" || o.pag !== inicioItem.pagina) o = daBarra(id)
        prepara(id, o); jan = raiz.janelaDe(id); t = E.DUR[c.de][efeito]; cobre = 0; pend = f; fase = "cobre"; opa.to = 1; opa.duration = jan ? 60 : 110; opa.restart() }
    function cancela() { if (!indo) return; if (raiz.casa.espera[ident]) raiz.casa.espera[ident] = "min"; pend = null; fase = "volta"; corre(t, 0, 1.25) }
    function larga() { if (!ativa) return; anima.stop(); opa.stop(); var f = pend; limpa(); if (f) f() }     // termina ja o que estava no meio
    function limpa() { var g = aoFim; aoFim = null; jan = null; if (g) Qt.callLater(g); fase = ""; pend = null; limite.stop(); socorro.stop(); t = 0 }

    NumberAnimation { id: anima; target: ab; property: "t"; onFinished: { if (ab.fase === "cresce") { ab.fase = "espera"; ab.solta() } else if (ab.fase === "volta") ab.limpa() } }
    NumberAnimation { id: opa; target: ab; property: "cobre"; easing.type: Easing.OutQuad; onFinished: { if (ab.fase === "some") ab.limpa(); else if (ab.fase === "cobre") { ab.fase = "volta"; var f = ab.pend; ab.pend = null; if (f) f(); ab.corre(ab.t, 0, 1.25) } } }
    Timer { id: limite; interval: 25000; onTriggered: if (ab.fase === "espera") { raiz.avisa("O app demorou para abrir"); ab.cancela() } }
    Timer { id: socorro; interval: 6000; onTriggered: if (ab.fase === "espera") ab.mostrou(ab.ident) }     // ja foi para a tela e nao desenhou: mostra como estiver

    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; preventStealing: true; onWheel: e => e.accepted = true }
    // na volta a imagem congela antes de o app sair da tela: escondido ele descarrega o fundo e as fotos, e encolhia so o texto
    // por baixo da imagem vai sempre a cor do painel, fechada: nada de ver a tela de tras
    Rectangle { visible: !!ab.jan; x: im.x; y: im.y; width: im.width; height: im.height; radius: Math.min(im.raio, height / 2, width / 2); opacity: ab.fase === "some" || ab.fase === "cobre" ? 0 : ab.cobre; color: ab.vira && ab.abrindo ? Qt.rgba(ab.nasceCor.r + (ab.fundo.r - ab.nasceCor.r) * ab.q.cm, ab.nasceCor.g + (ab.fundo.g - ab.nasceCor.g) * ab.q.cm, ab.nasceCor.b + (ab.fundo.b - ab.nasceCor.b) * ab.q.cm, 1) : ab.fundo }
    ImagemApp { id: im; enche: true; visible: !!ab.jan; janela: ab.jan; viva: ab.fase !== "volta"; acorda: ab.indo && !!ab.jan && ab.jan.interno; x: ab.fj ? ab.fj.x : 0; y: ab.fj ? ab.fj.y : 0; width: ab.fj ? ab.fj.w : 1; height: ab.fj ? ab.fj.h : 1
        raio: ab.fj ? Math.min(ab.fj.w / 2, ab.fj.h / 2, ab.fj.q) : 18; opacity: ab.cobre * ab.mostraIm }
    Rectangle { x: ab.q.f.x; y: ab.q.f.y; width: ab.q.f.w; height: ab.q.f.h; radius: ab.q.q; opacity: ab.q.op * ab.cobre; visible: opacity > 0 && !ab.jan
        color: ab.tinge(ab.q.cm) }
    Bolinha { ident: ab.ident; tam: 176; transformOrigin: Item.TopLeft; x: ab.fj ? ab.fj.x + (ab.fj.w - ab.c.r.w) / 2 : ab.q.i.x; y: ab.fj ? ab.fj.y + (ab.fj.h - ab.c.r.w) / 2 : ab.q.i.y; scale: (ab.fj ? ab.c.r.w : ab.q.i.w) / 176; opacity: ab.fj ? ab.cobre * (1 - ab.mostraIm) : ab.cobre }
    // demorou: roda em volta do icone, e a pilula deixa desistir
    Item { id: roda; property bool vista: false; anchors.centerIn: parent; width: 228; height: 228; opacity: vista && ab.fase === "espera" ? .9 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 180 } }
        Canvas { anchors.fill: parent; onPaint: { var x = getContext("2d"); x.reset(); x.lineWidth = 6; x.lineCap = "round"; x.strokeStyle = "white"; x.arc(114, 114, 108, -Math.PI / 2, 0); x.stroke() } }
        RotationAnimation on rotation { running: roda.visible; from: 0; to: 360; duration: 900; loops: Animation.Infinite }
        Timer { interval: 350; running: ab.fase === "espera"; onTriggered: roda.vista = true; onRunningChanged: if (!running && ab.fase !== "espera") roda.vista = false } }
    Item { width: 260; height: 56; x: (parent.width - width) / 2; y: parent.height - 56; visible: ab.fase === "espera" && roda.vista
        Risco { anchors.horizontalCenter: parent.horizontalCenter; y: 44 } MouseArea { anchors.fill: parent; onPressed: ab.cancela() } }      // "pressed", como a pilula de sempre: quem ouve "clicked" acende com o mouse em cima (passa.cpp)
}
