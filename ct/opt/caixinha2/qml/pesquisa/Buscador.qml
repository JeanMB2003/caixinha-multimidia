import QtQuick
// a janela de resultados: um Chromium so de busca, com a conta da pessoa. Fica encaixada na pagina que pediu (Resultado.qml); tocou num
// resultado, a mesma janela cresce ate a tela cheia (Janela.qml), e voltando aos resultados ela encolhe para o lugar de onde saiu.
// Quem avisa que saiu dos resultados e a extensao do Chromium (pq.pagina)
QtObject { id: n
    property var t: null           // toplevel
    property var s: null           // superficie
    property Item dono: null       // o Resultado que mostra
    property int uid: 0            // na tela cheia: a janela dela
    property bool espera1: false
    property bool falhou: false
    property bool carrega: false
    property bool mexendo: false   // crescendo ou encolhendo: quem pediu continua desenhado atras
    property string ultimo         // endereco dos resultados
    property var antes: null       // como a tela estava
    readonly property string estado: uid ? "fora" : t ? "aqui" : espera1 ? "abrindo" : falhou ? "falhou" : ""

    function pesquisa(q, aba, d) { abre(pq.endereco(q, aba), d) }
    function abre(u, d) { dono = d; ultimo = u; carrega = true; morre.stop()
        if (uid) { var v = uid; uid = 0; raiz.some(v) }
        if (t && pq.vai(u)) return
        espera1 = true; falhou = false; if (t) { var velha = t; t = null; s = null; velha.sendClose() }
        prazo.restart(); if (!pq.abre(u)) naoVeio() }
    function deNovo() { abre(ultimo, dono) }
    function naoVeio() { falhou = true; espera1 = false; carrega = false; prazo.stop() }
    function espera(id) { return espera1 && /^chrome-www\.google\./.test(id) }
    function recebe(t1, s1) { prazo.stop(); s = s1; t = t1; espera1 = false; carrega = false
        s1.surface.surfaceDestroyed.connect(() => { if (n.s === s1) { n.t = null; n.s = null; n.uid = 0; n.carrega = false; n.mexendo = false } }) }
    // saiu da vista: guarda uns minutos (a proxima busca abre na hora) e fecha. Com download andando, espera
    function larga(d) { if (dono === d && t && !uid) morre.restart() }
    function volta(d) { if (dono === d) morre.stop() }

    function mudou() { var p = pq.pagina; if (!t) return; if (p.u) carrega = !!p.carrega
        if (p.site && !uid && !mexendo) { if (dono && dono.vista) cresce() } else if (!p.site && p.u && uid && !mexendo) encolhe() }
    function janela() { return raiz.janelasDe("busca").find(w => w.uid === uid) || null }
    function cresce() { raiz.teclado = false; var r = dono.lugar(); mexendo = true
        antes = { a: raiz.a, b: raiz.b, dividida: raiz.dividida, corte: raiz.corte, solta: raiz.ehSolta(raiz.foco) ? raiz.foco : 0 }
        raiz.vindos[raiz.seq + 1] = { x: r.x, y: r.y - 52, w: r.w, h: r.h + 52 }; raiz.atras = raiz.dividida ? 0 : raiz.a
        var u = raiz.nova("busca", false, { toplevel: t, surface: s }); uid = u
        if (antes.solta) raiz.mexeSolta(antes.solta, { on: false })
        raiz.poe(u, "cheia"); fimCresce.restart() }
    function encolhe() { var w = janela(), q = antes; if (!w || !dono) return
        if (!raiz.visivel("busca")) return raiz.some(uid), uid = 0
        mexendo = true; antes = null
        if (q && raiz.a === uid && !raiz.dividida) { if (q.dividida) raiz.corte = q.corte; w.vaiPara = dono.lugar(); raiz.a = q.a; raiz.b = q.b; raiz.dividida = q.dividida; raiz.atras = 0; if (q.solta) raiz.solta(q.solta); raiz.versao++ }
        else { w.vaiPara = dono.lugar(); raiz.tiraDaTela(uid) }
        if (!dono.vista) dono.mostra(); raiz.devolveFoco() }
    // a janela chegou ao lugar pequeno: o app muda de tamanho, a pagina assume e a janela sai de cima
    function encolheu() { var v = uid; uid = 0; dono.mede(); tira.v = v; tira.restart() }
    property Timer tira: Timer { property int v: 0; interval: 260; onTriggered: { raiz.some(v); Qt.callLater(() => n.mexendo = false) } }
    property Timer fimCresce: Timer { interval: 900; onTriggered: { n.mexendo = false; n.mudou() } }
    property Timer prazo: Timer { interval: 20000; onTriggered: n.naoVeio() }
    property Timer morre: Timer { interval: 240000; onTriggered: if (n.t && !n.uid) { if (dl.v.ativos) restart(); else n.t.sendClose() } }
    property Connections c: Connections { target: pq; function onPaginaMudou() { n.mudou() } }
}
