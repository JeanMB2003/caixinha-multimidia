import QtQuick
import ".."
import "../abrir"
import "../barras"
import "../dividir"
import "../fotos" as Fo
import "../avisos" as Av
import "monitores.js" as Mon
import "../abrir/Efeitos.js" as E
// UMA tela. A Caixinha (Main.qml) e cada um dos outros monitores (Area.qml) sao esta mesma peca: barra, gaveta, tela inicial, abrir, dividir, tela cheia,
// arrastar, pilulas, menus e fotos. O que entra aqui vale para todos os monitores; nada disto pode ser escrito de novo para um deles.
// "raiz" e sempre a tela de quem pergunta; "casa" e a Caixinha, que guarda o que e de todas (lista de apps abertos, janelas soltas, foco)
Item { id: raiz
    property var casa: raiz
    property bool segundo: false            // nao e a Caixinha: sem hora, bandeja, central e teclado na barra
    property string chave: "caixinha"       // de quem e a arrumacao guardada
    property int num: 0                     // lugar em casa.telas
    readonly property var meu: casa.mons.find(m => m.n === num) || { id: "", x: 0, y: 0, w: width, h: height, n: num }
    readonly property real dx: meu.x; readonly property real dy: meu.y      // onde ela fica na mesa, contado a partir da Caixinha
    readonly property bool paisagem: width > height
    readonly property int areaH: height     // os apps usam a tela toda; a barra flutua por cima
    readonly property real vao: paisagem ? width : areaH      // lado por onde a tela se divide
    readonly property int canto: (aj.v.cantos_retos || []).indexOf(chave) < 0 ? 18 : 0

    // ---- quem esta nela: a = tela cheia ou primeira metade, b = segunda metade (0 = vazio)
    property int a: 0
    property int b: 0
    property bool dividida: false
    property real corte: vao / 2
    property real corteDoPar: 0             // onde estava a divisoria quando os dois guardaram juntos
    property bool mexeCorte: false
    property var par: []                    // os dois guardados juntos: um icone so na barra
    readonly property bool livre: a === 0 && !dividida
    onVaoChanged: { corteDoPar = 0; encaixe.esquece(); if (dividida) corte = vao / 2; encaixe.girou() }
    // ao dividir, as janelas soltas daqui ficam atras das metades, e tocar numa delas a traz
    property var atras: ({})
    onDivididaChanged: { pilula.lembra(); if (!dividida && a) saiu.restart(); menu.aberto = false; cobreSoltas() }
    function cobreSoltas() { var l = {}, s = casa.soltas; if (dividida) for (var k in s) if (s[k].on && +k !== casa.andando && casa.donoDe(+k) === raiz) l[k] = true; atras = l }
    function tem(u) { return !!u && (a === u || (dividida && b === u)) }
    function estaAqui(id) { var u = casa.uidDe(id); return !!u && casa.mons.length > 0 && casa.donoDe(u) === raiz }
    function vejo(id) { return estaAqui(id) && casa.visivel(id) }

    // ---- barra: fixa no inicio; com app na tela ela desce e fica a pilula (3,5 s a vista; o toque ali vale sempre)
    property bool gaveta: false; property bool mais: false; property bool central: false; property bool bandeja: false; property bool guardados: false; property bool teclado: false
    property bool cameraCheia: false
    property bool docaSubiu: false
    property bool prende1: false            // algo so da Caixinha segura a barra (Ajustes soltos)
    readonly property bool mexendo: inicioItem.editando || inicioItem.organizando || inicioItem.galeriaItem.aberta || inicioItem.persItem.aberta
    onMexendoChanged: if (mexendo) { gaveta = false; mais = false; menuApp.aberto = false; casa.guardaSoltas(raiz) }
    // video ou F11 de uma janela solta: enche o monitor, sem barra
    readonly property bool tomada: { var s = casa.soltas, f = 0; for (var k in s) if (s[k].on && (!f || s[k].z > s[f].z) && casa.donoDe(+k) === raiz) f = +k; return !!f && !!s[f].tela }
    readonly property bool docaPresa: voo.naBarra || gaveta || central || prende1 || mais || bandeja || guardados || arrasto.ativo || (menuApp.aberto && (menuApp.de === "barra" || menuApp.de === "mais"))
    readonly property bool docaVista: (livre && !tomada && !abertura.indo && !mexendo) || docaSubiu || docaPresa
    onDocaPresaChanged: if (!livre && docaPresa) docaSubiu = true
    readonly property string daqui: { var s = casa.soltas, l = [a, b, dividida, par].join(); for (var k in s) if (s[k].on && casa.donoDe(+k) === raiz) l += ";" + k; return l + (casa.foco && casa.donoDe(casa.foco) === raiz ? "." + casa.foco : "") }
    onDaquiChanged: { docaSubiu = false; pilula.lembra() }      // so o que mudou aqui mexe na barra daqui
    onDocaVistaChanged: pilula.lembra()
    readonly property real pe: teclado && !segundo ? tecladoItem.y : docaVista ? height - 74 : height - 14      // ate onde vai o que aparece embaixo
    function fechaPaineis() { gaveta = false; central = false; mais = false; bandeja = false; guardados = false; menuApp.aberto = false }

    // algo desta tela esta se mexendo: o papel vivo espera parado em todos os monitores (Main.qml)
    readonly property string gesto: [gaveta, mais, central, bandeja, guardados, teclado, mexendo, daqui].join()
    onGestoChanged: calma.restart()
    Timer { id: calma; interval: 420 }
    readonly property bool movendo: calma.running || abertura.ativa || voo.ativo || mexeCorte || trocou.running

    // ---- abrir, dividir, guardar
    function podeAqui(id) { return !segundo || casa.podeLa(id) }
    function poe(u, onde) {
        casa.largaDasOutras(u, raiz); casa.desprende(u); casa.mora[u] = chave; casa.foco = u
        var c0 = corteDe(u), o0 = onde === "cheia" ? 0 : outroDe(u, onde); if (par.indexOf(u) >= 0) par = []
        if (onde === "cheia") { a = u; b = 0; dividida = false }
        else {
            if (!dividida) { corte = c0; encaixe.esquece() }
            if (!dividida) b = onde === "cima" ? o0 : u      // antes de dividir: senao a metade parecia vazia por um instante, e a lista "Dividir com" piscava atras do app
            dividida = true
            if (onde === "cima") { a = u; b = o0 } else { b = u; a = o0 } }
        casa.versao++ }
    // onde fica a divisoria se este app for para uma metade: a de agora, a do par guardado, ou o meio
    function corteDe(u) { return dividida ? corte : u && !arrasto.separa && par.indexOf(u) >= 0 && corteDoPar ? corteDoPar : vao / 2 }
    // e quem fica na outra metade (0 = ainda vai escolher)
    function outroDe(u, onde) {
        if (dividida) { var o = onde === "cima" ? b : a; return o && o === u ? (onde === "cima" ? a : b) : o }      // ja estava do outro lado: os dois trocam
        if (u && !arrasto.separa && par.indexOf(u) >= 0) return par[0] === u ? par[1] : par[0]
        return a === u ? 0 : a }
    // "cima" e "baixo" sao esquerda e direita com a tela deitada
    function metade(onde, c) { var ini = onde === "baixo" ? c + 7 : 0, t = onde === "baixo" ? vao - c - 7 : c - 7; return paisagem ? { x: ini, y: 0, w: t, h: areaH } : { x: 0, y: ini, w: width, h: t } }
    function nomeMetade(onde) { return paisagem ? (onde === "cima" ? "Metade da esquerda" : "Metade da direita") : onde === "cima" ? "Metade de cima" : "Metade de baixo" }
    function voltaPar() { var q = par; par = []; a = q[0]; b = q[1]; corte = corteDoPar || vao / 2; dividida = true; casa.versao++ }
    // o par guardado, levado pelo icone: abre dividido nesta tela, de qual ela for. c = onde fica a divisoria (0 a 1), p = de onde os dois crescem (sem p, so vem guardado)
    function trazPar(us, c, p) { if (us.some(u => !casa.identDe(u))) return; fechaPaineis(); for (var u of us) { casa.largaDasOutras(u, raiz); casa.desprende(u); casa.mora[u] = chave }
        par = us; corteDoPar = Mon.par(c * vao); if (!p) { casa.versao++; return } casa.saiDe = { us: us, p: Qt.point(p.x + dx, p.y + dy) }; casa.foco = us[0]; voltaPar() }
    // a divisao inteira vai para a tela n, na mesma ordem e na mesma proporcao. Quem estava la fica guardado na barra de la
    function enviaPar(n) { var t = casa.telas[n]; if (!t || t === raiz || !dividida || !a || !b) return; var us = [a, b], ruim = us.find(u => !t.podeAqui(casa.identDe(u))); if (ruim) return casa.avisa(casa.nomeDe(ruim) + " só abre no " + casa.mons[0].nome)
        var k = t.paisagem ? 340 : 260, c = Mon.par(Mon.entre(k, t.vao * (encaixe.antes || corte) / vao, t.vao - k)), eu = raiz
        casa.rota.vaiPar(eu, t, us, c, () => { eu.dividida = false; eu.a = 0; eu.b = 0; t.trazPar(us, c / t.vao); casa.foco = us[0]
                us.forEach((u, i) => { var j = casa.janelasDe(casa.identDe(u)).find(w => w.uid === u), m = t.metade(i ? "baixo" : "cima", c); if (j) j.prepara(m.w, m.h) }) },      // ja se redesenha no tamanho de la, embaixo da folha
            () => { if (casa.telas.indexOf(t) >= 0 && t.par.length === 2 && us.every(u => t.par.indexOf(u) >= 0)) { casa.foco = us[0]; t.voltaPar() } }) }
    readonly property real corteDoParEm: corteDoPar ? corteDoPar / vao : .5
    // ja na vista em outro monitor: so vem para a frente la
    function frente(u) { if (casa.ehSolta(u)) casa.traz(u); else { casa.foco = u; casa.devolveFoco() } }
    function abre(id, onde, x, y, inteiro) {
        if (modoMus.quer) modoMus.sai()
        if (id === "busca") return pesqSolta.abre(null, "g")
        if (!podeAqui(id)) return casa.abre(id, onde === "cheia" ? "cheia" : "janela", 0, 0, inteiro)
        if (id === "trackpad" && onde === "cheia" && !inteiro && !casa.uidDe(id)) return abreSolto(id)      // nasce solto, como o touchpad virtual do Windows: o resto da tela continua a mao
        if ((abertura.indo && abertura.ident === id) || (voo.indo && voo.ident === id)) return
        fechaPaineis()
        var u = casa.uidDe(id), folha = onde === "cheia" && !dividida
        if (u) {
            if (onde === "cheia" && !estaAqui(id) && !(casa.interna(u) && !casa.visivel(id))) { var d = casa.donoDe(u); return casa.visivel(id) ? d.frente(u) : d.abre(id, "cheia", 0, 0) }      // esta em outro monitor: vem para a frente la, como no Windows. Pagina da caixinha guardada abre onde se tocou
            if (onde === "cheia" && casa.soltas[u] && estaAqui(id)) { if (casa.ehSolta(u) && casa.foco === u && !atras[u]) return minimiza(u); return solta(u) }
            if (onde === "cheia" && par.indexOf(u) >= 0) { casa.foco = u; return voltaPar() }
            if (onde === "cheia" && tem(u)) return minimiza(u)   // tocar no app que ja esta na tela guarda ele
            return folha ? abertura.abre(id, () => poe(u, onde)) : casa.visivel(id) ? poe(u, onde) : voo.abre(id, lugarDe(onde, id), () => poe(u, onde)) }
        if (casa.chegando.indexOf(id) >= 0) { casa.destino[id] = chave; casa.espera[id] = onde; if (folha) abertura.abre(id, null); else voo.abre(id, lugarDe(onde, id), null); casa.jaChegou(id); return }
        if (casa.paginas.indexOf(id) < 0 && cx.lanca(id)) { casa.destino[id] = chave; casa.espera[id] = onde; if (folha) abertura.abre(id, null); else { voo.abre(id, lugarDe(onde, id), null); abreMetade(onde) } return }
        var n = casa.nova(id, true, null, chave)
        if (folha) abertura.abre(id, () => poe(n, onde)); else voo.abre(id, lugarDe(onde, id), () => poe(n, onde)) }
    // o app ainda vai nascer: quem esta na tela ja abre espaco para ele, em vez de esperar
    function abreMetade(onde) { if (dividida || !a || (onde !== "cima" && onde !== "baixo")) return; corte = vao / 2; encaixe.esquece(); voo.reserva = true; if (onde === "cima") { b = a; a = 0 } dividida = true; casa.versao++ }
    // abre ou traz para a frente, sem nunca guardar (menu, gaveta, arrastar)
    function mostra(id, onde, inteiro) { var u = casa.uidDe(id)
        if (onde === "janela") return abreSolto(id)
        if (onde === "cheia" && vejo(id)) { if (casa.ehSolta(u)) casa.traz(u); else if (dividida) poe(u, "cheia") } else abre(id, onde, 0, 0, inteiro) }
    // pedido para ficar NESTE monitor, venha de onde vier (menu do app, arrastar entre monitores)
    function traz1(id, onde) { fechaPaineis(); var u = casa.uidDe(id)
        if (u && podeAqui(id) && casa.visivel(id) && !estaAqui(id) && !casa.rota.ativa) return casa.rota.vai(u, () => traz2(id, onde))      // esta na tela em outro monitor: viaja ate aqui
        traz2(id, onde) }
    function traz2(id, onde) { var u = casa.uidDe(id); if (!podeAqui(id)) return casa.mostra(id, "cheia"); if (!u || onde !== "janela") return u && casa.visivel(id) ? poe(u, onde) : u && onde === "cheia" ? abertura.abre(id, () => poe(u, onde)) : abre(id, onde, 0, 0, true)
        if (casa.soltas[u] && !estaAqui(id)) { casa.mexeSolta(u, Mon.muda(Mon.semTela(casa.soltas[u]), casa.monDe(u), meu)); casa.mora[u] = chave } solta(u) }
    function abreMinimizado(id) { if (casa.chegando.indexOf(id) >= 0) return; casa.destino[id] = chave; if (!cx.lanca(id)) { delete casa.destino[id]; return } gaveta = false; mais = false; casa.espera[id] = "min"; casa.chegaMais(id); voo.abre(id, null, null) }
    function trazMinimizado(id) { var u = casa.uidDe(id); if (!u) return; casa.largaDasOutras(u, raiz); casa.desprende(u); casa.mora[u] = chave; casa.versao++ }
    // onde uma janela solta nasce, em pontos daqui
    function nasce(id) { if (id === "trackpad") return paisagem ? { x: width - 620, y: height - 552, w: 600, h: 460, r: 18 } : { x: 20, y: height - 652, w: 680, h: 560, r: 18 }
        if (id && casa.daBandeja === id && !segundo) return { x: width - 482, y: pe - 8 - Math.min(660, pe - 20), w: 470, h: Math.min(660, pe - 20), r: 18 }
        var n = 0, s = casa.soltas; for (var k in s) if (casa.donoDe(+k) === raiz) n++; n %= 4
        var w = Mon.par(Math.min(paisagem ? 760 : 600, width - 40)), h = Mon.par(Math.min(paisagem ? 540 : 640, height - 120)), q = paisagem ? { x: 200 + n * 60, y: 24 + n * 26 } : { x: 60 + n * 34, y: 130 + n * 60 }
        return { x: Mon.par(Math.max(0, Math.min(width - w, q.x))), y: Mon.par(Math.max(0, Math.min(height - 84 - h, q.y))), w: w, h: h, r: 18 } }
    function lugarDe(onde, id) { if (onde === "janela") return nasce(id); return Object.assign({ r: 22, lado: onde }, metade(onde, corteDe(casa.uidDe(id)))) }
    function abreSolto(id) { if (!podeAqui(id)) return casa.abreSolto(id); fechaPaineis(); var u = casa.uidDe(id), g = casa.soltas[u]
        if (u) { if (casa.interna(u) && !casa.visivel(id) && !estaAqui(id)) { casa.desprende(u); casa.mora[u] = chave; g = null } else if (!estaAqui(id)) return casa.visivel(id) ? traz1(id, "janela") : casa.donoDe(u).abreSolto(id)
            return casa.visivel(id) ? solta(u) : voo.abre(id, g ? { x: g.x - dx, y: g.y - dy, w: g.w, h: g.h, r: 18 } : lugarDe("janela", id), () => solta(u)) }
        if (casa.chegando.indexOf(id) >= 0) { casa.destino[id] = chave; casa.espera[id] = "janela"; voo.abre(id, lugarDe("janela", id), null); return casa.jaChegou(id) }
        if (casa.paginas.indexOf(id) < 0 && cx.lanca(id)) { casa.destino[id] = chave; casa.espera[id] = "janela"; voo.abre(id, lugarDe("janela", id), null) } else { u = casa.nova(id, true, null, chave); voo.abre(id, lugarDe("janela", id), () => solta(u)) } }
    function solta(u) { if (!u) return; if (par.indexOf(u) >= 0) par = []      // saiu do par: senao tocar no outro o puxava de volta
        casa.viraJanela(u); soltaPar(u)
        if (!casa.soltas[u]) { var id = casa.identDe(u), g = nasce(id); if (tem(u)) tiraDaTela(u); casa.largaDasOutras(u, raiz); casa.mora[u] = chave; casa.mexeSolta(u, { x: g.x + dx, y: g.y + dy, w: g.w, h: g.h, on: true, max: null, tela: null }) } else casa.mexeSolta(u, { on: true })
        if (casa.daBandeja && casa.daBandeja === casa.identDe(u)) { casa.flutU = u; casa.daBandeja = "" } casa.traz(u); casa.versao++ }
    // na horizontal, soltar uma metade solta a outra tambem: ela fica onde estava, com a pilula em cima e parando na barra. Em pe, a que sobra toma a tela
    function soltaPar(u) { if (!paisagem || !dividida || !tem(u)) return; var o = a === u ? b : a, r = metade(a === u ? "baixo" : "cima", corte); dividida = false; a = 0; b = 0; if (!o) return
        casa.viraJanela(o); casa.mora[o] = chave; casa.mexeSolta(o, { x: r.x + dx, y: r.y + dy, w: r.w, h: areaH - Mon.BARRA, on: true, max: null, tela: null, z: ++casa.altoZ }) }
    function inverte() { trocou.restart(); var q = a; a = b; b = q; casa.versao++ }
    function minimiza(u) { var d = casa.donoDe(u); if (d !== raiz) return d.minimiza(u)
        if (casa.ehSolta(u)) { casa.mexeSolta(u, { on: false }); casa.versao++; return }
        if (dividida && a && b && aj.v.min_par === "juntos") { corteDoPar = encaixe.antes || corte; par = [a, b]; dividida = false; a = 0; b = 0; casa.versao++; return }      // o par guarda junto
        if (!dividida && a === u) return abertura.volta(casa.identDe(u), () => tiraDaTela(u))
        tiraDaTela(u) }
    function tiraDaTela(u) { var d = casa.donoDe(u); if (d !== raiz && !tem(u)) return d.tiraDaTela(u)
        if (dividida) { if (tem(u)) { var r = a === u ? b : a; dividida = false; a = r; b = 0 } } else if (a === u) a = 0
        casa.versao++ }
    function tira(u) { var d = casa.donoDe(u); if (d !== raiz) return d.tira(u); if (tem(u)) { if (dividida) tiraDaTela(u); else minimiza(u) } else if (casa.ehSolta(u)) { casa.mexeSolta(u, { on: false }); casa.versao++ } }
    function vaiInicio() { if (inicioItem.pastaItem.aberta) inicioItem.pastaItem.fecha(); if (abertura.indo) return abertura.cancela(); inicioItem.vaiCasa(livre); if (a && !dividida) { fechaPaineis(); abertura.volta(casa.identDe(a), limpaTela) } else limpaTela() }
    function limpaTela() { inicioItem.marcados = []; inicioItem.galeriaItem.aberta = false; inicioItem.persItem.aberta = false; inicioItem.editando = false; inicioItem.organiza(false); fechaPaineis(); if (!segundo) ajustesSolto.aberto = false; if (dividida && a && b && aj.v.min_par === "juntos") { corteDoPar = corte; par = [a, b] } dividida = false; a = 0; b = 0; casa.guardaSoltas(raiz) }
    readonly property var chegandoAqui: casa.chegando.filter(i => (casa.destino[i] || "caixinha") === chave)
    // o app acabou de criar a janela dele
    function recebe(id, u, onde) {
        if (onde === "min") { casa.versao++; return }
        if (onde === "janela") { if (voo.indo && voo.ident === id) voo.depois(() => solta(u)); else solta(u); return }
        if (onde === "cheia" && dividida && (!a || !b)) onde = a ? "baixo" : "cima"   // ha uma metade esperando app
        if (onde === "cheia" && !dividida && abertura.indo && abertura.ident === id) abertura.depois(() => poe(u, onde)); else if (voo.indo && voo.ident === id) voo.depois(() => poe(u, onde)); else poe(u, onde) }
    // o monitor vai sair (casa.saiTela): o que esta nele, para voltar igual quando ele voltar
    function retrato() { return { a: a, b: b, dividida: dividida, corte: corte / vao, par: par, corteDoPar: corteDoPar / vao } }
    function refaz(q) { var ok = u => u && casa.identDe(u) && !casa.visivel(casa.identDe(u)) ? u : 0, x = ok(q.a), y = ok(q.b); for (var u of [x, y].concat(q.par)) if (u && casa.identDe(u)) casa.mora[u] = chave
        if (q.dividida && x && y) { corte = Mon.par(q.corte * vao); a = x; b = y; dividida = true } else a = x || y; if (q.par.length && q.par.every(ok)) { par = q.par; corteDoPar = q.corteDoPar * vao } casa.versao++ }
    function centro(id) { return barra.centro(id) }
    function centroNaMesa(id) { var p = barra.centro(id); return Qt.point(p.x + dx, p.y + dy) }

    // ---- as pecas. Os nomes valem tambem para as paginas abertas nesta tela
    property alias inicioItem: inicioItem; property alias gavetaItem: gavetaItem; property alias barra: barra; property alias barraItem: barra; property alias miniaturas: miniaturas
    property alias abertura: abertura; property alias voo: voo; property alias arrasto: arrasto; property alias zonas: zonas; property alias destinos: destinos; property alias menuApp: menuApp
    property alias escolhe: escolhe; property alias encaixe: encaixe; property alias pux: pux; property alias menu: menu; property alias pilula: pilula; property alias pilulaCheia: pilulaCheia
    property alias fotoItem: fotoItem; property alias passeio: passeio; property alias confirma: confirma; property alias ponteiro: ponteiro; property alias ponteiroItem: ponteiro; property alias avisosItem: avisosItem
    readonly property bool vendoFoto: fotoItem.aberta || passeio.aberto
    // o que so a Caixinha tem por cima da tela inicial, e a faz sumir ou recuar
    property bool tapada: false; property bool recua: false; property bool paraAlto: false; property bool semInicio: false
    onGavetaChanged: { if (gaveta) { casa.soEstaGaveta(raiz); central = false; mais = false; bandeja = false; guardados = false; gavetaItem.reabre() } else gavetaItem.fechaPasta(); gavetaItem.digitando = false; teclado = false }
    onMaisChanged: if (mais) { gaveta = false; central = false; bandeja = false; guardados = false }

    Inicio { id: inicioItem; z: ocupado || organizando || galeriaItem.aberta || persItem.aberta ? 4 : 0; anchors.fill: parent; opacity: raiz.livre && !raiz.semInicio ? abertura.q.ho : 0; scale: raiz.livre && !raiz.gaveta && !raiz.recua ? 1 : E.recuo(raiz.width, raiz.height, 77); visible: opacity > 0 && !raiz.tapada
        transform: [Scale { origin.x: abertura.q.hx; origin.y: abertura.q.hyo; xScale: abertura.q.hs; yScale: abertura.q.hs }, Translate { y: abertura.q.hy }]
        Behavior on opacity { enabled: !abertura.ativa; NumberAnimation { duration: 240 } } Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } }
    // atras das duas metades, so com a divisao parada: a borda delas cai em meio pixel do monitor e o papel de parede vazava como uma linha.
    // Some na hora ao sair, senao escurece o inicio. E, enquanto um app cresce ate a metade dele, o vao que o outro vai deixando tem a cor do painel, nunca o papel de parede
    Rectangle { anchors.fill: parent; readonly property bool abrindo: raiz.dividida && (trocou.running || (voo.indo && !!voo.ate && voo.ate.r !== 18)) || (saiu.running && raiz.a !== 0); color: pux.assentou && !abrindo ? "black" : Qt.rgba(raiz.casa.painel.r, raiz.casa.painel.g, raiz.casa.painel.b, 1); visible: pux.assentou || abrindo }
    Timer { id: saiu; interval: 380 }      // de dividida para um so: o papel de parede nao aparece no vao enquanto ele cresce
    readonly property alias trocando: trocou.running
    Timer { id: trocou; interval: 480 }      // os dois da divisao trocando de lugar
    Dividir { id: escolhe }      // metade vazia: escolher o segundo app
    Encaixe { id: encaixe }
    // puxador da tela dividida
    Item { id: pux; visible: raiz.dividida; z: raiz.trocando ? 1.5 : 3      // invertendo, os dois passam por cima dela, nos dois sentidos
        readonly property bool pe: !raiz.paisagem
        function jan(u) { raiz.casa.versao; reps.count; for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && u && w.uid === u && w.f === 1) return w } return null }
        readonly property var ja: jan(raiz.a); readonly property var jb: jan(raiz.b)
        readonly property real fimA: ja ? (pe ? ja.y + ja.height - raiz.dy : ja.x + ja.width - raiz.dx) : 0
        readonly property bool assentou: raiz.dividida && (!raiz.a || (!!ja && (raiz.mexeCorte || Math.abs(fimA - raiz.corte + 7) < 3))) && (!raiz.b || !!jb)      // so aparece com os apps no lugar
        readonly property real onde: raiz.mexeCorte || raiz.trocando || !(ja || jb) ? raiz.corte : jb ? (pe ? jb.y - raiz.dy : jb.x - raiz.dx) - 7 : fimA + 7       // colado na janela, inclusive no meio da animacao
        property bool ficou: false; onAssentouChanged: if (assentou) ficou = true; onVisibleChanged: if (!visible) ficou = false      // enquanto o segundo app abre, a pilula continua no lugar
        x: pe ? 0 : onde - 22; y: pe ? onde - 22 : 0; width: pe ? raiz.width : 44; height: pe ? 44 : raiz.areaH
        Rectangle { anchors.centerIn: parent; readonly property int gr: pux.assentou ? 14 : 16; width: pux.pe ? parent.width : gr; height: pux.pe ? gr : parent.height; color: "black"; opacity: pux.ja || pux.jb ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } }      // o vao entre os dois
        Risco { opacity: pux.assentou || pux.ficou ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 160 } } anchors.centerIn: parent; pe: !pux.pe }
        MouseArea { id: pm; anchors.centerIn: parent; width: pux.pe ? 220 : 44; height: pux.pe ? 44 : 220; preventStealing: true; property real y0; property bool mexeu: false
            onPressed: e => { y0 = pux.pe ? e.y : e.x; mexeu = false }
            onPositionChanged: e => { var q = mapToItem(raiz, e.x, e.y), y = pux.pe ? q.y : q.x; if (!mexeu && Math.abs((pux.pe ? e.y : e.x) - y0) < 10) return; mexeu = true; raiz.mexeCorte = true; menu.aberto = false; raiz.corte = encaixe.prende(y) }
            onReleased: { if (!mexeu) { menu.aberto = !menu.aberto; return } raiz.mexeCorte = false; var h = raiz.vao, meio = Math.abs(raiz.corte - h / 2) < (encaixe.ativo ? 20 : 60); if (meio) raiz.corte = encaixe.prende(h / 2); encaixe.escolheu(meio) }
            onCanceled: raiz.mexeCorte = false } }
    MenuDivisao { id: menu; z: 6 }

    MouseArea { z: 5; anchors.fill: parent; visible: raiz.gaveta || raiz.mais || raiz.bandeja || raiz.guardados; acceptedButtons: Qt.AllButtons; onPressed: { raiz.gaveta = false; raiz.mais = false; raiz.bandeja = false; raiz.guardados = false } }
    Gaveta { id: gavetaItem; z: 5; x: 14; readonly property real base: raiz.teclado && !raiz.segundo ? tecladoItem.lugar - 10 : raiz.height - 86
        // sai do botao de apps e volta para ele, sempre fechada
        property real v: raiz.gaveta || abertura.daGaveta ? 1 : 0; Behavior on v { enabled: !abertura.daGaveta && !(abertura.ativa && abertura.c.de === "gav"); NumberAnimation { duration: raiz.gaveta ? 320 : 256; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.gaveta ? [.2, 0, 0, 1, 1, 1] : [1, 0, .8, 1, 1, 1] } }
        transformOrigin: Item.BottomLeft; scale: .1 + .9 * v; layer.enabled: v > 0 && v < 1; layer.smooth: true; layer.textureSize: Qt.size(Math.round(width * 1.5), Math.round(height * 1.5))
        y: base - height; opacity: abertura.daGaveta ? abertura.q.go : raiz.gaveta && raiz.segundo && recua ? .01 : Math.min(1, v * 9); visible: opacity > 0; enabled: raiz.gaveta
        transform: Translate { y: abertura.q.gy }
        Behavior on y { enabled: gavetaItem.v === 1; NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } }
    BarraMais { z: 6.5 }
    // barra levantada por cima de um app: tocar fora so a guarda
    MouseArea { z: 4.5; anchors.fill: parent; visible: raiz.docaSubiu && !raiz.livre && !raiz.docaPresa; onPressed: raiz.docaSubiu = false }
    Timer { interval: raiz.peloMouse && ponteiro.visible ? 350 : 4000; running: raiz.docaSubiu && !raiz.docaPresa && !barra.tocando && !(ponteiro.visible && ponteiro.y > raiz.height - 84); onTriggered: raiz.docaSubiu = false }
    Barra { id: barra; z: 7; enabled: raiz.docaVista; x: 8; width: raiz.width - 16; height: 66; y: raiz.docaVista ? raiz.height - 74 : raiz.height + 36; opacity: raiz.docaVista ? 1 : 0; visible: y < raiz.height + 32
        Behavior on y { NumberAnimation { duration: raiz.docaVista ? 300 : 240; easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.docaVista ? [.2, 0, 0, 1, 1, 1] : [1, 0, .8, 1, 1, 1] } } Behavior on opacity { NumberAnimation { duration: 220 } } }
    Abertura { id: abertura; z: 7.5; anchors.fill: parent }
    Voo { id: voo; z: abertura.z; anchors.fill: parent }
    Viagem { z: 7.6; anchors.fill: parent }
    Miniaturas { id: miniaturas; z: 7.3 }
    // a pilula de baixo: entra e sai pela borda. Dividido ela nao aparece, e o dedo chama a barra na beirada toda
    Item { id: pilula; z: 7; width: 220; height: 32; x: (raiz.width - width) / 2; y: raiz.height - 32; readonly property bool vale: !raiz.docaVista && !raiz.livre && !raiz.tomada; visible: vale || risco.y < 33
        function lembra() { if (raiz.docaVista || raiz.dividida) { apaga.stop(); risco.vista = false } else { risco.vista = true; apaga.restart() } }
        Timer { id: apaga; interval: 3500; onTriggered: risco.vista = false }
        Risco { id: risco; property bool vista: false; readonly property bool fica: vista && pilula.vale; anchors.horizontalCenter: parent.horizontalCenter; y: fica ? 20 : 34; opacity: raiz.docaVista ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 75 } }
            Behavior on y { NumberAnimation { duration: risco.fica ? 200 : 240; easing.type: Easing.BezierSpline; easing.bezierCurve: risco.fica ? [.2, 0, 0, 1, 1, 1] : [1, 0, .8, 1, 1, 1] } } }
        MouseArea { anchors.fill: parent; enabled: pilula.vale && !raiz.dividida; visible: enabled; preventStealing: true; onPressed: raiz.docaSubiu = true } }
    MouseArea { z: 7; visible: raiz.dividida && pilula.vale; width: parent.width; height: 10; y: raiz.height - 10; preventStealing: true; onPressed: e => { if (e.source === Qt.MouseEventNotSynthesized) e.accepted = false; else raiz.docaSubiu = true } }
    // mouse encostado embaixo, ou parado em cima da pilula: a barra sobe, sem clicar. Saiu de cima dela, desce
    readonly property bool noPe: !docaVista && !livre && !tomada && !mexendo && !casa.andando && !arrasto.ativo && ponteiro.visible && (ponteiro.y >= height - 3 || (risco.vista && ponteiro.y >= height - 24 && Math.abs(ponteiro.x - width / 2) < 75))
    property bool peloMouse: false; onDocaSubiuChanged: if (!docaSubiu) peloMouse = false
    onNoPeChanged: if (noPe) pilula.lembra()
    Timer { interval: 220; running: raiz.noPe; onTriggered: { raiz.docaSubiu = true; raiz.peloMouse = true } }
    // a pilula do alto: de quem esta em tela cheia e, na horizontal, de cada metade. Em pe as metades nao se soltam
    readonly property bool altoPara: docaPresa || abertura.indo || voo.indo || cameraCheia || vendoFoto || descansa.aberto || paraAlto || mexendo || tomada
    PilulaCheia { id: pilulaCheia; z: 7; app: raiz.dividida ? 0 : raiz.a; para: raiz.altoPara }
    PilulaCheia { z: 7; metade: "cima"; app: raiz.dividida && raiz.paisagem ? raiz.a : 0; para: raiz.altoPara || raiz.mexeCorte }
    PilulaCheia { z: 7; metade: "baixo"; app: raiz.dividida && raiz.paisagem ? raiz.b : 0; para: raiz.altoPara || raiz.mexeCorte }

    readonly property var encDela: casa.alvoEnc && casa.alvoEnc.m.n === num ? casa.alvoEnc : null      // janela solta encostada na beirada daqui: onde ela vai encaixar
    Av.Pilha { id: avisosItem; z: 8.6 }
    Zonas { id: zonas; z: 9 }
    Destinos { id: destinos; z: 9 }
    Arrasto { id: arrasto; z: 9 }
    // ver foto: por cima de tudo desta tela. Uma por vez: abrir em uma fecha a das outras
    Fo.Foto1 { id: fotoItem; anchors.fill: parent; z: 9.3; onAbertaChanged: if (aberta) raiz.casa.soEstaFoto(raiz) }
    Fo.Passeio { id: passeio; anchors.fill: parent; z: 9.35; onAbertoChanged: if (aberto) raiz.casa.soEstaFoto(raiz) }
    MenuApp { id: menuApp; z: 9.5 }
    Confirma { id: confirma; z: 9.8 }
    Moldura { z: 19; monitor: raiz.chave }
    PorCima { z: 19.5; anchors.fill: parent; monitor: raiz.meu.id }
    Ponteiro { id: ponteiro; z: 20 }
}
