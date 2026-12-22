import QtQuick
// o lado da tela das acoes (acoes/lista.py): botao, tecla, Quíron, Home Assistant e app do PC caem todos aqui
Item {
    id: q
    readonly property int naFrente: raiz.b && raiz.dividida ? raiz.b : raiz.a
    function atual() { return raiz.ehSolta(raiz.foco) ? raiz.identDe(raiz.foco) : raiz.a ? raiz.identDe(raiz.a) : raiz.b ? raiz.identDe(raiz.b) : "" }
    function acorda() { if (descansa.aberto) descansa.fecha() }
    function poe(onde) { var i = atual(); if (i) raiz.poe(raiz.uidDe(i), onde); else raiz.avisa("Nenhum app na tela") }
    readonly property var mapa: ({
        abrir: v => { acorda(); raiz.mostra(v, "cheia") },
        abrir_minimizado: v => { if (raiz.acha(v) < 0) raiz.abreMinimizado(v) },
        inicio: () => { acorda(); raiz.vaiInicio() },
        central: v => { acorda(); var g = v === "cameras" ? "cams" : v; if (!g) { raiz.central = !raiz.central; return } if (!centralItem.nomes[g] && !centralItem.paginaDe[g] && g !== "bt" && g !== "servidor") return; raiz.central = true; centralItem.vai(g) },
        avisos: () => { acorda(); raiz.central = true; if (centralItem.vai) centralItem.vai("avisos") },
        pasta: v => { acorda(); raiz.vaiInicio(); inicioItem.abrePastaDe(v) },
        busca: () => { acorda(); buscaMus.abre() },
        casa_solta: v => casaSolta.abre(v), flutuante: v => casaSolta.abre(v),
        ajustes: v => { acorda(); raiz.gaveta = false; if (raiz.visivel("ajustes")) { raiz.central = false; if (v) raiz.ajustesPag = v } else ajustesSolto.abre(v) },
        app_info: v => { if (!raiz.app(v)) return raiz.avisa("Não achei esse app"); raiz.appInfo = v; q.mapa.ajustes("app") },
        guardados: v => { acorda(); raiz.guardados = v === "abrir" ? true : v ? false : !raiz.guardados },
        bandeja: v => { acorda(); raiz.bandeja = v === "abrir" ? true : v ? false : !raiz.bandeja }, bandeja_app: v => { acorda(); bandejaItem.abreChave(v) },
        gaveta: () => { acorda(); raiz.gaveta = !raiz.gaveta },
        teclado: () => raiz.teclado = !raiz.teclado,
        descanso: v => { if (v === "sair") descansa.fecha(); else if (v === "escuro") descansa.escurece(); else if (descansa.aberto) descansa.fecha(); else descansa.abre() },
        cheia: () => q.poe("cheia"), cima: () => q.poe("cima"), baixo: () => q.poe("baixo"),
        janela: () => { var i = atual(); if (!i) return raiz.avisa("Nenhum app na tela"); var u = raiz.uidDe(i); if (raiz.ehSolta(u)) raiz.poe(u, "cheia"); else raiz.solta(u) },
        minimizar: () => { if (raiz.ehSolta(raiz.foco)) raiz.minimiza(raiz.foco); else if (raiz.a || raiz.b) raiz.minimiza(raiz.a || raiz.b) },
        fechar: () => { var i = atual(); if (i) raiz.fecha(raiz.uidDe(i)) },
        troca: () => trocaItem.anda(1), trocavolta: () => trocaItem.anda(-1), trocafim: () => trocaItem.abre(),
        foto_tela: () => foto(), logo: () => { acorda(); logoItem.comeca() },
        poe_no_inicio: v => { acorda(); raiz.vaiInicio(); inicioItem.adiciona("app", { app: v }) }, esvazia_lixeira: () => { acorda(); raiz.esvaziaLixo() },
        escapa: () => raiz.escapa() })
    function foto() { var d = new Date(), n = Qt.formatDateTime(d, "yyyy-MM-dd_HH-mm-ss"); raiz.grabToImage(r => raiz.avisa(r.saveToFile(cx.pastaFotos() + "/tela-" + n + ".png") ? "Foto da tela guardada" : "Não deu para guardar a foto"), Qt.size(raiz.width * 2, raiz.height * 2)) }
    Connections { target: acoes; function onTela(n, v) { var f = q.mapa[n]; if (f) f(v); else console.log("acao sem tela:", n) } }
}
