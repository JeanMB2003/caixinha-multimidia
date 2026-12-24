import QtQuick
import "ajustes/Indice.js" as I
// o lado da tela das acoes (acoes/lista.py): botao, tecla, Quíron, Home Assistant e app do PC caem todos aqui
Item {
    id: q
    readonly property int naFrente: raiz.b && raiz.dividida ? raiz.b : raiz.a
    function atual() { return raiz.ehSolta(raiz.foco) ? raiz.identDe(raiz.foco) : raiz.a ? raiz.identDe(raiz.a) : raiz.b ? raiz.identDe(raiz.b) : "" }
    function acorda() { if (descansa.aberto) descansa.fecha(); if (modoMus.quer) modoMus.sai() }
    function poe(onde) { var i = atual(); if (i) raiz.poe(raiz.uidDe(i), onde); else raiz.avisa("Nenhum app na tela") }
    readonly property var mapa: ({
        abrir: v => { acorda(); raiz.mostra(v, "cheia") },
        abrir_minimizado: v => { if (raiz.acha(v) < 0) raiz.abreMinimizado(v) },
        inicio: () => { acorda(); raiz.vaiInicio() },
        central: v => { acorda(); var g = v === "cameras" ? "cams" : v; if (!g) { raiz.central = !raiz.central; return } if (!centralItem.nomes[g] && !centralItem.paginaDe[g] && g !== "bt" && g !== "servidor") return; raiz.central = true; centralItem.vai(g) },
        avisos: () => { acorda(); raiz.central = true; if (centralItem.vai) centralItem.vai("avisos") },
        pasta: v => { acorda(); raiz.vaiInicio(); inicioItem.abrePastaDe(v) },
        pesquisar: v => { acorda(); var s = (v || "").trim(), y = /^youtube( |$)/i.test(s); if (y) s = s.slice(8).trim(); pesqSolta.abre(null, y ? "y" : "g", s) },
        pesquisar_falando: v => { acorda(); pesqSolta.abre(null, /^youtube/i.test(v || "") ? "y" : "g", "", true) },
        busca: () => { acorda(); buscaMus.abre() },
        casa_solta: v => casaSolta.abre(v), flutuante: v => casaSolta.abre(v),
        ajustes: v => { if (I.noApp(v)) return q.assistente(v); acorda(); raiz.gaveta = false; if (raiz.visivel("ajustes")) { raiz.central = false; if (v) raiz.ajustesPag = v } else ajustesSolto.abre(v) },
        app_info: v => { if (!raiz.app(v)) return raiz.avisa("Não achei esse app"); raiz.appInfo = v; q.mapa.ajustes("app") },
        // paginas da tela inicial: numero, nome do app, proxima, anterior ou vazio (a da casinha)
        pagina: v => { acorda(); raiz.vaiInicio(); var i = q.qualPagina(v); if (i < 0) raiz.avisa("Não achei essa página"); else inicioItem.vaiPagina(i) },
        paginas: () => { acorda(); raiz.vaiInicio(); inicioItem.organiza(true) },
        pagina_inicial: v => { var i = q.qualPagina(v); if (i < 0) return raiz.avisa("Não achei essa página"); inicioItem.poeCasa(inicioItem.pags.get(i).pid); raiz.avisa("A tela inicial agora é a página " + (i + 1)) },
        usar_como_pagina: v => { var a = q.appDe(v); if (!a) return raiz.avisa("Esse app não vira página"); acorda(); raiz.vaiInicio(); inicioItem.usaComoPagina(a) },
        tirar_pagina: v => { var a = q.appDe(v), i = a ? inicioItem.paginaDoApp(a) : -1; if (i < 0) raiz.avisa("Não achei essa página"); else inicioItem.tiraPagina(i) },
        guardados: v => { acorda(); raiz.guardados = v === "abrir" ? true : v ? false : !raiz.guardados },
        bandeja: v => { acorda(); raiz.bandeja = v === "abrir" ? true : v ? false : !raiz.bandeja }, bandeja_app: v => { acorda(); bandejaItem.abreChave(v) },
        gaveta: () => { acorda(); raiz.gaveta = !raiz.gaveta },
        teclado: () => raiz.teclado = !raiz.teclado,
        descanso: v => { if (v === "sair") descansa.fecha(); else if (v === "escuro") descansa.escurece(); else if (descansa.aberto) descansa.fecha(); else descansa.abre() },
        modo_musica: v => { v = raiz.simples(v || "").trim(); var n = /^\d$/.test(v) ? +v : ["disco", "montanhas", "barras", "liquido"].indexOf(v); if (v === "sair") modoMus.sai(); else if (n >= 0) { if (modoMus.quer) modoMus.vaiCena(n); else if (!/^\d$/.test(v)) { modoMus.abre(null); modoMus.vaiCena(n) } } else if (v === "abrir") modoMus.abre(null); else if (modoMus.quer) modoMus.sai(); else modoMus.abre(null) },
        cheia: () => q.poe("cheia"), cima: () => q.poe("cima"), baixo: () => q.poe("baixo"),
        janela: () => { var i = atual(); if (!i) return raiz.avisa("Nenhum app na tela"); var u = raiz.uidDe(i); if (raiz.ehSolta(u)) raiz.poe(u, "cheia"); else raiz.solta(u) },
        minimizar: () => { if (raiz.ehSolta(raiz.foco)) raiz.minimiza(raiz.foco); else if (raiz.a || raiz.b) raiz.minimiza(raiz.a || raiz.b) },
        fechar: () => { var i = atual(); if (i) raiz.fecha(raiz.uidDe(i)) },
        troca: () => trocaItem.anda(1), trocavolta: () => trocaItem.anda(-1), trocafim: () => trocaItem.abre(),
        foto_tela: () => foto(), logo: () => { acorda(); logoItem.comeca() },
        poe_no_inicio: v => { acorda(); raiz.vaiInicio(); inicioItem.adiciona("app", { app: v }) }, esvazia_lixeira: () => { acorda(); raiz.esvaziaLixo() },
        escapa: () => raiz.escapa() })
    // as partes do assistente moram no app dele. Vindo da central ou dos Ajustes, a seta de voltar cai la de novo
    function assistente(v) { var c = raiz.central, j = c ? "" : ajustesSolto.aberto ? "solto" : raiz.visivel("ajustes") ? "cheia" : ""; acorda(); raiz.gaveta = false; raiz.central = false; ajustesSolto.aberto = false; raiz.assistentePede = { parte: v, central: c, ajustes: j }; raiz.mostra("devquiron", "cheia") }
    function appDe(v) { var s = raiz.simples(v || "").trim(); return inicioItem.appsPagina.find(a => a === s || raiz.simples(raiz.nomeApp(a)) === s) || "" }
    function qualPagina(v) { var s = raiz.simples(v || "").trim(), i = inicioItem.pagina; if (!s || s === "inicio") return inicioItem.casaIndice
        if (s === "proxima") return Math.min(i + 1, inicioItem.pags.count - 1); if (s === "anterior") return Math.max(0, i - 1); if (/^\d+$/.test(s)) return +s >= 1 && +s <= inicioItem.pags.count ? +s - 1 : -1
        var a = appDe(s); return a ? inicioItem.paginaDoApp(a) : -1 }
    function foto() { var d = new Date(), n = Qt.formatDateTime(d, "yyyy-MM-dd_HH-mm-ss"); raiz.grabToImage(r => raiz.avisa(r.saveToFile(cx.pastaFotos() + "/tela-" + n + ".png") ? "Foto da tela guardada" : "Não deu para guardar a foto"), Qt.size(raiz.width * 2, raiz.height * 2)) }
    Connections { target: acoes; function onTela(n, v) { var f = q.mapa[n]; if (f) f(v); else console.log("acao sem tela:", n) } }
}
