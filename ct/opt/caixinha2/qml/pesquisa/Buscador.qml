import QtQuick
// a janela de resultados: um Chromium so de busca, com a conta da pessoa, encaixado na pagina que pediu (Resultado.qml).
// Ela nunca vira navegador: sem abas nem barra de endereco, parecia outro programa.
// Quem avisa que saiu dos resultados e a extensao do Chromium (pq.pagina)
QtObject { id: n
    property var t: null           // toplevel
    property var s: null           // superficie
    property Item dono: null       // o Resultado que mostra
    property bool espera1: false
    property bool falhou: false
    property bool carrega: false
    property string ultimo         // endereco dos resultados
    readonly property string estado: t ? "aqui" : espera1 ? "abrindo" : falhou ? "falhou" : ""

    function pesquisa(q, aba, d) { abre(pq.endereco(q, aba), d) }
    function abre(u, d) { dono = d; ultimo = u; carrega = true; morre.stop()
        if (t && pq.vai(u)) return
        espera1 = true; falhou = false; if (t) { var velha = t; t = null; s = null; velha.sendClose() }
        prazo.restart(); if (!pq.abre(u)) naoVeio() }
    function deNovo() { abre(ultimo, dono) }
    function naoVeio() { falhou = true; espera1 = false; carrega = false; prazo.stop() }
    function espera(id) { return espera1 && /^chrome-www\.google\./.test(id) }
    function recebe(t1, s1) { prazo.stop(); s = s1; t = t1; espera1 = false; carrega = false
        s1.surface.surfaceDestroyed.connect(() => { if (n.s === s1) { n.t = null; n.s = null; n.carrega = false; n.levou = false } }) }
    // saiu da vista: guarda uns minutos (a proxima busca abre na hora) e fecha. Com download andando, espera
    function larga(d) { if (dono === d && t) morre.restart() }
    function volta(d) { if (dono === d) morre.stop() }

    // tocou num resultado: o site abre numa aba do Chromium de sempre, e aqui a janela volta para a lista
    property bool levou: false
    function mudou() { var p = pq.pagina; if (!t) return; if (p.u) carrega = !!p.carrega
        if (!p.site) levou = false
        else if (!levou && dono && dono.vista) { levou = true; desiste.restart(); wd.abreLink(p.u); pq.resultados(ultimo) } }
    property Timer desiste: Timer { interval: 8000; onTriggered: n.levou = false }
    property Timer prazo: Timer { interval: 20000; onTriggered: n.naoVeio() }
    property Timer morre: Timer { interval: 240000; onTriggered: if (n.t) { if (dl.v.ativos) restart(); else n.t.sendClose() } }
    property Connections c: Connections { target: pq; function onPaginaMudou() { n.mudou() } }
}
