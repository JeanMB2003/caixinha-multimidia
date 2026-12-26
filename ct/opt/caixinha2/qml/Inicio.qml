import QtQuick
import "inicio"
import "widgets/Catalogo.js" as Cat
// Tela inicial: paginas em grade. So sabe POSICAO; o que cada widget mostra esta em widgets/.
// Em pe 8x14, deitada 14x8. O widget tem o tamanho que quiser (em pontos): a grade so diz quantas casas ele ocupa.
Item {
    id: ini
    readonly property bool deitada: width > height
    readonly property string modo: deitada ? "deitada" : "pe"
    readonly property int cols: Math.floor((width - 48) / pw)      // escala normal: 8x14 em pe, 14x8 deitada
    readonly property int lins: Math.floor((height - my - 98) / ph)
    readonly property real pw: deitada ? 88 : 84
    readonly property real ph: deitada ? 76 : 82
    readonly property real mx: (width - cols * pw) / 2
    readonly property real my: deitada ? 14 : 18
    // as bolinhas das paginas: no meio do vao entre os icones e a barra, e nunca a menos de 16 dela (com a tela baixa, logo abaixo dos icones)
    readonly property real pontosY: Math.round(Math.max(my + lins * ph - 6, Math.min(height - 118, (my + lins * ph + height - 74) / 2 - 14)))
    property bool editando: false
    property string sel: ""            // widget com as alcas
    property string levado: ""         // widget no dedo
    property bool carregou: false
    property alias pagina: pg.currentIndex
    readonly property bool vista: visible && opacity > .5
    readonly property var model: itens
    readonly property bool ocupado: editando || levado !== ""
    property bool presa: false         // mouse segurando um icone: a pagina nao passa
    readonly property bool coberto: org.aberto || galeria.aberta || pers.aberta || pastaAb.aberta      // painel por cima: os widgets de baixo nao respondem
    property var marcados: []          // escolhidos com a caixa do mouse

    ListModel { id: itens; dynamicRoles: false }
    ListModel { id: pgs }
    readonly property string mesa: raiz.segundo ? raiz.chave : ""      // cada monitor tem as suas paginas; "" = a propria caixinha
    onMesaChanged: if (carregou) carrega()
    Component.onDestruction: if (guarda.running) salvaJa()

    // ---- guardar e abrir
    function carrega() {
        var eu = pgs.count && pagina >= 0 ? pgs.get(pagina).pid : "", t = JSON.parse(mesa ? wd.arrumacaoDe(mesa, modo, cols, lins) : wd.arrumacao(modo, cols, lins))
        carregou = false; mao.chegando = ""; mao.la = false; itens.clear(); pgs.clear(); sel = ""; levado = ""; foras = []; casaPid = t.casa
        for (var p of t.paginas) pgs.append(p)
        for (var i of t.itens) if (Cat.T[i.tipo]) itens.append(linha(i))
        acertaPaginas(); if (!casaPid) casaPid = pgs.get(0).pid; versao++; carregou = true; salta(eu && indiceDe(eu) >= 0 ? indiceDe(eu) : casaIndice) }
    function linha(i) { return { uid: i.uid, tipo: i.tipo, pag: i.pag | 0, col: i.col | 0, lin: i.lin | 0, lw: +i.lw, lh: +i.lh, fixo: !!i.fixo, livre: !!i.livre, dx: +i.dx || 0, dy: +i.dy || 0, cfgt: JSON.stringify(i.cfg || {}) } }
    function salva() { if (carregou) guarda.restart() }
    function salvaJa() { guarda.stop(); var t = tudo([]); if (mesa) wd.guardaDe(mesa, modo, t); else wd.guarda(modo, t); foras = [] }
    function tudo(menos) { var l = []; for (var i = 0; i < itens.count; i++) { var o = itens.get(i); if (o.uid === mao.chegando || menos.indexOf(o.uid) >= 0) continue; l.push({ uid: o.uid, tipo: o.tipo, pag: o.pag, col: o.col, lin: o.lin, lw: o.lw, lh: o.lh, fixo: o.fixo, livre: o.livre, dx: o.dx, dy: o.dy, cfg: JSON.parse(o.cfgt) }) } var q = []; for (i = 0; i < pgs.count; i++) { o = pgs.get(i); q.push({ pid: o.pid, app: o.app, fica: o.fica }) } return JSON.stringify({ paginas: q, casa: casaPid, itens: l, fora: foras }) }
    // ---- para a tela inicial do outro monitor. Cada uma tem a sua arrumacao: sai daqui e entra la (Mao.qml, ou pelo menu)
    readonly property var outro: paraQual || (raiz.mons.length > 1 ? (raiz.casa.telas[raiz.segundo ? 0 : raiz.mons[1].n] || raiz.casa).inicioItem : null)
    property var paraQual: null      // a que esta debaixo do ponteiro (Mao.qml)
    readonly property bool recebendo: carregou && vista && !coberto && levado === "" && raiz.livre
    function tiraQuieto(uid) { var i = acha(uid); if (i >= 0) itens.remove(i) }
    // o mesmo item, com numeros daqui e do tamanho que cabe aqui
    function vindo(o) { var n = +novoUid().slice(1), u = "w" + n, c = JSON.parse(o.cfgt); function troca(l) { l.forEach(m => { m.uid = "w" + (++n); if (m.cfg && m.cfg.membros) troca(m.cfg.membros) }) } if (o.tipo === "grupo") troca(c.membros || [])
        return linha({ uid: u, tipo: o.tipo, pag: pagina, col: 0, lin: 0, lw: Math.min(o.lw, cols * pw - 16), lh: Math.min(o.lh, lins * ph - 12), livre: o.livre, cfg: c }) }
    function acomoda(o) { var l = vindo(o), v; l.livre = false; for (var p = pagina; ; p++) { v = vaga(naPagina(p, ""), casasW(l.lw), casasH(l.lh), 0, 0); if (v) break } l.pag = p; l.col = v.col; l.lin = v.lin; itens.append(l); acertaPaginas(); return p }
    // l = os daqui que vao; posto = o primeiro ja tem lugar la. So saem daqui com tudo gravado; se nao gravar, la volta ao que era
    function entrega(l, posto) { var d = outro, p = -1; if (!d) return; l = l.filter(u => pega(u)); l.slice(posto ? 1 : 0).forEach(u => { p = d.acomoda(pega(u)) })
        if (!wd.passa(mesa, modo, tudo(l), d.mesa, d.modo, d.tudo([]), l)) { d.carrega(); return cx.aviso("Não consegui guardar: ficou onde estava") }
        foras = []; d.foras = []; if (p >= 0 && !posto) d.vaiPagina(p); marcados = []; if (l.indexOf(sel) >= 0) sel = ""
        l.forEach(u => { var o = pega(u), t = o.tipo === "grupo" ? Cat.uids(JSON.parse(o.cfgt).membros || []) : []; [u].concat(t).forEach(x => nativos.fecha(x)); tiraQuieto(u) }); if (!ocupado) tiraVazias() }
    Timer { id: guarda; interval: 700; onTriggered: ini.salvaJa() }
    readonly property string casas: cols + "x" + lins
    onCasasChanged: if (carregou) Qt.callLater(() => { if (!guarda) return; if (guarda.running) guarda.stop(); carrega() })
    onModoChanged: if (carregou) { if (guarda.running) guarda.stop(); carrega() }
    Component.onCompleted: carrega()

    // ---- contas da grade
    function casasW(l) { return Math.max(1, Math.min(cols, Math.ceil((l + 8) / pw))) }
    function casasH(h) { return Math.max(1, Math.min(lins, Math.ceil((h + 6) / ph))) }
    function acha(uid) { for (var i = 0; i < itens.count; i++) if (itens.get(i).uid === uid) return i; return -1 }
    function temApp(id) { for (var i = 0; i < itens.count; i++) { var o = itens.get(i), c = o.tipo === "app" || o.tipo === "pasta" ? JSON.parse(o.cfgt) : {}; if (c.app === id || (c.apps || []).indexOf(id) >= 0) return true } return false }
    function pega(uid) { var i = acha(uid); return i < 0 ? null : itens.get(i) }
    function ehLivre(uid) { var o = pega(uid); return !!o && o.livre }
    function poe(uid, d) { var i = acha(uid); if (i < 0) return; for (var k in d) itens.setProperty(i, k, d[k]); salva() }
    function ret(o) { return { uid: o.uid, col: o.col, lin: o.lin, cw: casasW(o.lw), ch: casasH(o.lh), fixo: o.fixo } }
    function naPagina(pag, fora) { if (appDa(pag)) return [{ uid: "", col: 0, lin: 0, cw: cols, ch: lins, fixo: true }]; var l = [], junto = levado && marcados.indexOf(levado) >= 0; for (var i = 0; i < itens.count; i++) { var o = itens.get(i); if (o.pag === pag && o.uid !== fora && !(junto && marcados.indexOf(o.uid) >= 0)) l.push(ret(o)) } return l }
    function bate(a, b) { return a.col < b.col + b.cw && b.col < a.col + a.cw && a.lin < b.lin + b.ch && b.lin < a.lin + a.ch }
    function vaga(l, cw, ch, c0, l0) {      // lugar livre mais perto de (c0, l0)
        var melhor = null, dm = 1e9
        for (var y = 0; y + ch <= lins; y++) for (var x = 0; x + cw <= cols; x++) { var d = (x - c0) * (x - c0) + (y - l0) * (y - l0); if (d >= dm) continue
            var r = { col: x, lin: y, cw: cw, ch: ch }; if (!l.some(o => bate(o, r))) { melhor = r; dm = d } }
        return melhor }
    // poe um bloco nesse lugar; quem estava ali abre caminho para a frente ou para tras. {col, lin, muda} ou null = nao cabe
    // preso: o bloco fica exatamente ali (mudando de tamanho); solto, ele se ajeita no lugar de quem empurrou
    function encaixe(uid, pag, col, lin, cw, ch, preso) {
        var todos = naPagina(pag, uid).filter(o => !ehLivre(o.uid)), r = { col: col, lin: lin, cw: cw, ch: ch }, sai = todos.filter(o => bate(o, r))
        var ordem = (a, b) => a.lin - b.lin || a.col - b.col
        var cobre = o => (Math.min(o.col + o.cw, r.col + cw) - Math.max(o.col, r.col)) * (Math.min(o.lin + o.ch, r.lin + ch) - Math.max(o.lin, r.lin)) / Math.min(cw * ch, o.cw * o.ch)
        if (!sai.length) return { col: col, lin: lin, muda: [] }
        if (!preso) {
            var alvo = sai.reduce((a, b) => cobre(b) > cobre(a) ? b : a)
            if (cobre(alvo) <= .5) { var v = vaga(todos, cw, ch, col, lin); if (v && Math.abs(v.col - col) < 2 && Math.abs(v.lin - lin) < 2) return { col: v.col, lin: v.lin, muda: [] } }   // so encostou: vai ao lado
            if (alvo.fixo) return null
            if (alvo.cw === cw && alvo.ch === ch) {
                r.col = alvo.col; r.lin = alvo.lin; sai = [alvo]
                var eu = pega(uid)
                if (eu && eu.pag === pag && casasW(eu.lw) === cw && casasH(eu.lh) === ch) {      // mesmo tamanho: a fila entre os dois anda uma casa
                    var f = todos.filter(o => !o.fixo && o.cw === cw && o.ch === ch).concat([{ uid: "", col: eu.col, lin: eu.lin }]).sort(ordem), a = f.findIndex(o => !o.uid), b = f.findIndex(o => o.uid === alvo.uid), d = b > a ? 1 : -1, muda = []
                    for (var k = a; k !== b; k += d) muda.push({ uid: f[k + d].uid, col: f[k].col, lin: f[k].lin })
                    return { col: r.col, lin: r.lin, muda: muda } } } }
        if (sai.some(o => o.fixo)) return null
        var longe = (o, q) => (Math.abs(o.col - q.col) + Math.abs(o.lin - q.lin)) * o.cw * o.ch
        // cada um empurra o seguinte, de casa em casa, ate achar um buraco
        function corre(d) {
            var postos = [r], resto = todos.filter(o => sai.indexOf(o) < 0), fila = sai.slice(), muda = [], custo = 0
            for (var n = 0; fila.length; n++) {
                if (n > 60) return null
                fila.sort((x, y) => d * ordem(x, y)); var o = fila.shift(), c0 = o.col % o.cw, c = o.col, l = o.lin, q
                do { c += d * o.cw
                    if (c < 0) { c = c0 + (Math.floor((cols - c0) / o.cw) - 1) * o.cw; l -= o.ch } else if (c + o.cw > cols) { c = c0; l += o.ch }
                    if (l < 0 || l + o.ch > lins) return null
                    q = { uid: o.uid, col: c, lin: l, cw: o.cw, ch: o.ch } } while (postos.some(x => bate(x, q)) || resto.some(x => x.fixo && bate(x, q)))
                fila = fila.concat(resto.filter(x => bate(x, q))); resto = resto.filter(x => !bate(x, q))
                postos.push(q); muda.push(q); custo += longe(o, q) }
            return { muda: muda, custo: custo } }
        // ou cada um vai para o buraco mais perto
        function perto() {
            var fica = todos.filter(o => sai.indexOf(o) < 0).concat([r]), muda = [], custo = 0
            for (var o of sai.slice().sort((a, b) => b.cw * b.ch - a.cw * a.ch)) { var v = vaga(fica, o.cw, o.ch, o.col, o.lin); if (!v) return null; v.uid = o.uid; fica.push(v); muda.push(v); custo += longe(o, v) * 1.5 }
            return { muda: muda, custo: custo } }
        var bom = [corre(1), corre(-1), perto()].filter(x => x).sort((a, b) => a.custo - b.custo)[0]
        return bom ? { col: r.col, lin: r.lin, muda: bom.muda } : null }
    // ---- paginas (o resto em inicio/Organiza.qml). Um app ocupa a pagina inteira: nenhum widget entra nela
    property string casaPid; property var foras: []; property int versao: 0
    readonly property var pags: pgs
    readonly property bool organizando: org.aberto
    readonly property int casaIndice: { versao; return Math.max(0, indiceDe(casaPid)) }
    readonly property var appsPagina: ["casa", "cameras", "links", "relogio", "musicas", "arquivos", "fotos", "monitor"]
    function indiceDe(pid) { for (var i = 0; i < pgs.count; i++) if (pgs.get(i).pid === pid) return i; return -1 }
    function paginaDoApp(id) { versao; for (var i = 0; i < pgs.count; i++) if (pgs.get(i).app === id) return i; return -1 }
    function appDa(p) { return p >= 0 && p < pgs.count ? pgs.get(p).app : "" }
    function temNa(p) { for (var i = 0; i < itens.count; i++) if (itens.get(i).pag === p) return true; return false }
    function branca(fica) { return { pid: "p" + Date.now().toString(36) + pgs.count, app: "", fica: !!fica } }
    function acertaPaginas() { var m = 0; for (var i = 0; i < itens.count; i++) m = Math.max(m, itens.get(i).pag)
        while (pgs.count <= m) pgs.append(branca())
        var sobra = () => !appDa(pgs.count - 1) && !temNa(pgs.count - 1)
        if (ocupado) { if (!sobra()) pgs.append(branca()) }
        else while (pgs.count > 1 && sobra() && !pgs.get(pgs.count - 1).fica) { if (pg.currentIndex >= pgs.count - 1) pg.currentIndex = pgs.count - 2; pgs.remove(pgs.count - 1) }
        versao++ }
    function some1(p) { for (var i = 0; i < itens.count; i++) if (itens.get(i).pag > p) itens.setProperty(i, "pag", itens.get(i).pag - 1); pgs.remove(p) }
    function tiraVazias() { var eu = pagina >= 0 && pagina < pgs.count ? pgs.get(pagina).pid : "", era = pagina, n = pgs.count
        for (var p = pgs.count - 1; p >= 0; p--) if (pgs.count > 1 && !appDa(p) && !pgs.get(p).fica && !temNa(p)) some1(p)
        acertaPaginas(); if (pgs.count !== n) salta(indiceDe(eu) >= 0 ? indiceDe(eu) : Math.min(era, pgs.count - 1)); salva() }
    function salta(i) { pg.highlightMoveDuration = 0; pg.forceLayout(); pg.currentIndex = i; pg.positionViewAtIndex(i, ListView.SnapPosition); pg.highlightMoveDuration = 280 }
    function vaiPagina(i) { if (i >= 0 && i < pgs.count) pg.currentIndex = i }
    // botao de inicio: vindo de um app ja mostra a pagina da casinha; estando aqui, desliza ate ela
    function vaiCasa(desliza) { if (organizando) org.some(); if (desliza) vaiPagina(casaIndice); else if (pagina !== casaIndice) salta(casaIndice) }
    function poeCasa(pid) { casaPid = pid; versao++; salva() }
    function movePagina(a, b) { if (a === b || a < 0 || b < 0 || a >= pgs.count || b >= pgs.count) return; var eu = pgs.get(pagina).pid
        for (var i = 0; i < itens.count; i++) { var q = itens.get(i).pag, n = q === a ? b : a < b && q > a && q <= b ? q - 1 : a > b && q >= b && q < a ? q + 1 : q; if (n !== q) itens.setProperty(i, "pag", n) }
        pgs.move(a, b, 1); versao++; salta(indiceDe(eu)); salva() }
    function novaPagina(app) { var i = app ? paginaDoApp(app) : -1; if (i >= 0) return i
        var p = branca(true); if (app) { p.app = app; p.fica = false } pgs.append(p); versao++; movePagina(pgs.count - 1, 0); return 0 }      // pagina nova entra a esquerda: a da casinha fica no meio, como no Android
    function usaComoPagina(app) { var i = novaPagina(app); vaiPagina(i); cx.aviso(raiz.nomeApp(app) + " agora é uma página da tela inicial") }
    function tiraPagina(i) { if (i < 0 || i >= pgs.count) return; if (pgs.count < 2) return cx.aviso("Precisa ficar pelo menos uma página")
        var eu = pgs.get(pagina).pid, l = []; for (var k = 0; k < itens.count; k++) if (itens.get(k).pag === i) l.push(itens.get(k).uid)
        foras = foras.concat([pgs.get(i).pid]); for (var u of l) { var o = pega(u), t = o.tipo === "grupo" ? Cat.uids(JSON.parse(o.cfgt).membros || []) : []; itens.remove(acha(u)); [u].concat(t).forEach(x => nativos.fecha(x)) }
        some1(i); acertaPaginas(); salta(indiceDe(eu) >= 0 ? indiceDe(eu) : Math.min(i, pgs.count - 1)); salva() }
    function organiza(sim) { if (sim === false) return org.fecha(); editando = false; levado = ""; org.abre() }
    onOcupadoChanged: if (carregou) { if (ocupado) acertaPaginas(); else tiraVazias() }
    onVistaChanged: if (!vista && levado === "") { editando = false; sel = ""; marcados = []; pastaAb.aberta = false; org.some() }
    onEditandoChanged: { sel = ""; marcados = []; if (editando) { raiz.gaveta = false; raiz.mais = false; raiz.central = false } }

    // ---- por, tirar, agrupar
    function novoUid() { var n = 1; for (var i = 0; i < itens.count; i++) { var o = itens.get(i), t = [o.uid].concat(o.tipo === "grupo" ? Cat.uids(JSON.parse(o.cfgt).membros || []) : []); for (var u of t) n = Math.max(n, (+String(u).slice(1) || 0) + 1) } return "w" + n }
    function adiciona(tipo, cfg, lw, lh) {
        var e = Cat.estilo(tipo, (cfg || {}).estilo), wq = Math.min(lw || e[3], cols * pw - 16), hq = Math.min(lh || e[4], lins * ph - 12), cw = casasW(wq), ch = casasH(hq)
        for (var p = pg.currentIndex; ; p++) { var v = vaga(naPagina(p, ""), cw, ch, 0, 0); if (v) break }
        var u = novoUid(); itens.append(linha({ uid: u, tipo: tipo, pag: p, col: v.col, lin: v.lin, lw: wq, lh: hq, fixo: false, cfg: cfg || {} }))
        acertaPaginas(); salva(); pg.currentIndex = p
        cx.aviso(p === 0 ? "Está na tela inicial" : "Está na página " + (p + 1)); return u }
    function remove(uid, px, py) { var w = itemDe(uid); if (w && w.sai && w.perto) w.sai(px, py); else remove1(uid) }
    function remove1(uid) { var o = pega(uid); if (!o) return; var t = [uid]; if (o.tipo === "grupo") t = t.concat(Cat.uids(JSON.parse(o.cfgt).membros || [])); itens.remove(acha(uid)); if (sel === uid) sel = ""; t.forEach(u => nativos.fecha(u)); if (!ocupado) tiraVazias(); salva() }
    function agrupavel(t) { return !!Cat.T[t] && !Cat.solto(t) }
    function podeAgrupar(a, b) { if (!a || !b || a.uid === b.uid) return false; if (a.tipo === "app") return b.tipo === "app" || b.tipo === "pasta"; return agrupavel(a.tipo) && agrupavel(b.tipo) }
    function fundo(o) { return o.tipo === "grupo" ? Cat.fundura({ tipo: "grupo", cfg: JSON.parse(o.cfgt) }) : 0 }
    // ---- pastas de apps
    function poeNaPasta(uid, alvo) { var a = pega(uid), b = pega(alvo), id = JSON.parse(a.cfgt).app, c
        if (b.tipo === "pasta") { c = JSON.parse(b.cfgt); if (c.apps.indexOf(id) >= 0) novoDaPasta = ""; if (c.apps.indexOf(id) < 0) c.apps = c.apps.concat([id]); poe(alvo, { cfgt: JSON.stringify(c) }) }
        else { var outro = JSON.parse(b.cfgt).app; if (outro === id) return cx.aviso("É o mesmo app"); itens.append(linha({ uid: novoUid(), tipo: "pasta", pag: b.pag, col: b.col, lin: b.lin, lw: b.lw, lh: b.lh, fixo: b.fixo, livre: b.livre, dx: b.dx, dy: b.dy, cfg: { nome: "", apps: [outro, id] } })); itens.remove(acha(alvo)) }
        itens.remove(acha(uid)); salva() }
    function saiuDaPasta(uid, id) { var o = pega(uid); if (!o) return; var c = JSON.parse(o.cfgt); c.apps = c.apps.filter(x => x !== id)
        if (c.apps.length > 1) poe(uid, { cfgt: JSON.stringify(c) })
        else { var q = o, d = c.apps.length ? linha({ uid: novoUid(), tipo: "app", pag: q.pag, col: q.col, lin: q.lin, lw: q.lw, lh: q.lh, fixo: q.fixo, livre: q.livre, dx: q.dx, dy: q.dy, cfg: { app: c.apps[0] } }) : null; itens.remove(acha(uid)); if (d) itens.append(d) }
        salva() }
    property string novoDaPasta: ""
    function tiraDaPasta(uid, id) { pastaAb.fecha(); adiciona("app", { app: id }); saiuDaPasta(uid, id) }
    function desfazPasta(uid) { var o = pega(uid), l = JSON.parse(o.cfgt).apps, p = o.pag, e = Cat.estilo("app", ""); itens.remove(acha(uid)); soltaMembros(p, l.map((a, i) => ({ uid: "p" + i, tipo: "app", cfg: { app: a } })).filter(m => raiz.app(m.cfg.app)), true); salva() }
    function abrePasta(u) { pastaAb.abre(u) }
    function abrePastaDe(nome) { var q = raiz.simples(nome || ""); for (var i = 0; i < itens.count; i++) { var o = itens.get(i); if (o.tipo === "pasta" && raiz.simples(JSON.parse(o.cfgt).nome || "").indexOf(q) >= 0) { pg.currentIndex = o.pag; return pastaAb.abre(o.uid) } } cx.aviso("Não achei essa pasta") }
    // solta da grade ou prende de volta (no lugar mais perto, sem ficar por cima de ninguem)
    function solta1(uid, livre) { var o = pega(uid); if (!o || o.livre === livre) return; if (livre) return poe(uid, { livre: true, dx: 0, dy: 0 })
        var cw = casasW(o.lw), ch = casasH(o.lh), c = Math.max(0, Math.min(o.col, cols - cw)), l = Math.max(0, Math.min(o.lin, lins - ch)), p = o.pag, v; for (; ; p++) { v = vaga(naPagina(p, uid).filter(x => !ehLivre(x.uid)), cw, ch, c, l); if (v) break }
        poe(uid, { livre: false, dx: 0, dy: 0, pag: p, col: v.col, lin: v.lin }) }
    // ---- marcados com a caixa do mouse
    function juntaMarcados() { var l = marcados.slice(); marcados = []; var t = l.map(u => pega(u)).filter(o => o), alvo = (t.find(o => o.tipo === "pasta" || o.tipo === "grupo") || t[0]).uid
        for (var u of l) { if (u === alvo) continue; var n = itens.count; agrupa(u, alvo); if (!pega(alvo) && itens.count < n) alvo = itens.get(itens.count - 1).uid } }
    function levaMarcados(u, dp, dc, dl, dx, dy) { for (var m of marcados) { if (m === u) continue; var o = pega(m); if (!o) continue
        var pag = Math.max(0, o.pag + dp), cw = casasW(o.lw), ch = casasH(o.lh), c = Math.max(0, Math.min(cols - cw, o.col + dc)), l = Math.max(0, Math.min(lins - ch, o.lin + dl)), q = pag, v
        for (; ; q++) { v = vaga(naPagina(q, m).filter(x => marcados.indexOf(x.uid) < 0 || x.uid === u || feitos.indexOf(x.uid) >= 0), cw, ch, c, l); if (v) break }
        feitos.push(m); poe(m, { pag: q, col: v.col, lin: v.lin }) } feitos = [] }
    property var feitos: []
    function agrupa(uid, alvo) {            // uid entra no lugar do alvo
        var a = pega(uid), b = pega(alvo); if (!podeAgrupar(a, b)) return
        if (a.tipo === "app") return poeNaPasta(uid, alvo)
        var membro = o => ({ uid: o.uid, tipo: o.tipo, cfg: JSON.parse(o.cfgt), lw: o.lw, lh: o.lh })      // lembra o tamanho para quando sair do grupo
        var ma = membro(a), c, aw = a.lw, ah = a.lh, tw = b.lw, th = b.lh, novo = alvo
        // grupo em cima de outro: entra como pagina na rolagem dele. Um passa de lado e o de dentro passa para cima (ou o contrario)
        if (a.tipo === "grupo") {
            var entra = fundo(a) > 1 ? JSON.parse(a.cfgt).membros : [ma], cb = JSON.parse(b.cfgt), dentroDele = b.tipo === "grupo" && (cb.estilo !== "juntos" || fundo(b) > 1)
            if (dentroDele) { cb.membros = Cat.cruza(cb.estilo, cb.membros.concat(entra)); itens.remove(acha(uid)); poe(alvo, { cfgt: JSON.stringify(cb) }) }
            else { novo = novoUid(); c = { estilo: "lado", membros: Cat.cruza("lado", [membro(b)].concat(entra)) }; itens.append(linha({ uid: novo, tipo: "grupo", pag: b.pag, col: b.col, lin: b.lin, lw: tw, lh: th, fixo: b.fixo, livre: b.livre, dx: b.dx, dy: b.dy, cfg: c })); itens.remove(acha(uid)); itens.remove(acha(alvo)) } }
        else if (b.tipo === "grupo") { c = JSON.parse(b.cfgt); c.membros = (c.membros || []).concat([ma]); itens.remove(acha(uid)); poe(alvo, { cfgt: JSON.stringify(c) }); if (c.estilo === "juntos") cresce(alvo, tw, th, aw, ah) }
        else { var mudo = Math.max(aw, tw) <= 340 && Math.max(ah, th) <= 180; novo = novoUid()      // dois pequenos ficam lado a lado, cada um do tamanho que era
            c = { estilo: mudo ? "juntos" : "lado", membros: [membro(b), ma] }; var d = linha({ uid: novo, tipo: "grupo", pag: b.pag, col: b.col, lin: b.lin, lw: b.lw, lh: b.lh, fixo: b.fixo, cfg: c }); itens.remove(acha(uid)); itens.remove(acha(alvo)); itens.append(d); if (mudo) cresce(novo, tw, th, aw, ah) }
        salva(); cx.aviso("Widgets agrupados. Segure nele para personalizar") }
    // o grupo cresce para caber quem entrou: para o lado, para baixo ou, sem espaco, fica como esta
    function cresce(uid, tw, th, aw, ah) { var o = pega(uid), W = cols * pw - 16, H = lins * ph - 12, tenta = [[tw + aw, Math.max(th, ah)], [Math.max(tw, aw), th + ah]]; if (tw > th * 2.6) tenta.reverse()
        for (var t of tenta) { if (t[0] > W || t[1] > H) continue; var cw = casasW(t[0]), ch = casasH(t[1]), m = null, c, l
            // o canto que mexe em menos vizinhos: cresce para a direita/baixo ou para a esquerda/cima
            for (var p of [[o.col, o.lin], [o.col + casasW(o.lw) - cw, o.lin], [o.col, o.lin + casasH(o.lh) - ch]]) { var pc = Math.max(0, Math.min(p[0], cols - cw)), pl = Math.max(0, Math.min(p[1], lins - ch)), n = encaixe(uid, o.pag, pc, pl, cw, ch, true); if (n && (!m || n.muda.length < m.muda.length)) { m = n; c = pc; l = pl } }
            if (m) { m.muda.forEach(x => poe(x.uid, { col: x.col, lin: x.lin })); poe(uid, { lw: t[0], lh: t[1], col: c, lin: l }); return } } }
    // grupo com grupo dentro, dois jeitos: um de cada vez (rola) ou os dois a vista no mesmo cartao, com a barrinha no meio
    function poeJuntos(uid, sim) { var o = pega(uid), c = JSON.parse(o.cfgt), W = cols * pw - 16, H = lins * ph - 12, ms = c.membros.map(m => { var e = Cat.estilo(m.tipo, (m.cfg || {}).estilo), x = Object.assign({}, m, { lw: m.lw || e[3], lh: m.lh || e[4] }); delete x.peso; return x })
        // widgets soltos ao lado de um grupo: viram um grupinho que passa, para o cartao nao ficar gigante. Na volta, saem dele
        var so = ms.filter(m => m.tipo !== "grupo")
        if (sim && so.length > 1 && so.length < ms.length) { var g = { uid: novoUid(), tipo: "grupo", cfg: { estilo: "lado", avulso: true, membros: so }, lw: Math.max(...so.map(m => m.lw)), lh: Math.max(...so.map(m => m.lh)) }, k = ms.indexOf(so[0]); ms = ms.filter(m => m.tipo === "grupo"); ms.splice(Math.min(k, ms.length), 0, g) }
        if (!sim) ms = ms.reduce((l, m) => l.concat(m.tipo === "grupo" && m.cfg.avulso ? m.cfg.membros : [m]), [])
        var ls = ms.map(m => m.lw), hs = ms.map(m => m.lh), soma = l => l.reduce((a, b) => a + b, 0), mx = l => Math.max(...l), t, tenta
        c.estilo = sim ? "juntos" : "lado"; c.membros = Cat.cruza(c.estilo, ms)
        if (!sim) { tenta = [["auto", mx(ls), mx(hs)]]; if (c.era) tenta.unshift(["auto", c.era[0], c.era[1]]); delete c.era }
        else { c.era = [o.lw, o.lh]; tenta = [["pilha", mx(ls), soma(hs)], ["lado", Math.min(W, soma(ls)), mx(hs)]]; if (soma(ls) <= W && soma(ls) * mx(hs) < mx(ls) * soma(hs)) tenta.reverse(); tenta = tenta.concat([["pilha", o.lw, soma(hs)], ["lado", soma(ls), o.lh]]).filter(q => q[2] <= H) }
        for (t of tenta) if (cabeEm(uid, Math.min(W, t[1]), Math.min(H, t[2]), o.pag)) { c.eixo = t[0]; poe(uid, { cfgt: JSON.stringify(c) }); return salva() }
        // sem espaco nesta pagina: vai para a primeira em que cabe
        t = tenta[0]; if (!t) return cx.aviso("Não cabe mostrar tudo junto")
        for (var p = o.pag + 1; ; p++) if (cabeEm(uid, Math.min(W, t[1]), Math.min(H, t[2]), p)) break
        c.eixo = t[0]; poe(uid, { cfgt: JSON.stringify(c) }); acertaPaginas(); pg.currentIndex = p; salva() }
    function cabeEm(uid, lw, lh, pag) { var o = pega(uid); if (o.livre) { poe(uid, { lw: lw, lh: lh }); return true }
        var cw = casasW(lw), ch = casasH(lh), c = Math.max(0, Math.min(o.col, cols - cw)), l = Math.max(0, Math.min(o.lin, lins - ch)), n = pag === o.pag ? encaixe(uid, pag, c, l, cw, ch, true) : null
        if (n) n.muda.forEach(x => poe(x.uid, { col: x.col, lin: x.lin }))
        else { var v = vaga(naPagina(pag, uid).filter(x => !ehLivre(x.uid)), cw, ch, c, l); if (!v) return false; c = v.col; l = v.lin }
        poe(uid, { lw: lw, lh: lh, pag: pag, col: c, lin: l }); return true }
    // cfg novo do grupo; quem saiu volta para a tela
    function soltaMembros(pag, ms, renomeia) { for (var m of ms) { var e = Cat.estilo(m.tipo, (m.cfg || {}).estilo), lw = Math.min(m.lw || e[3], cols * pw - 16), lh = Math.min(m.lh || e[4], lins * ph - 12), cw = casasW(lw), ch = casasH(lh); for (var p = pag; ; p++) { var v = vaga(naPagina(p, ""), cw, ch, 0, 0); if (v) break } itens.append(linha({ uid: renomeia ? novoUid() : m.uid, tipo: m.tipo, pag: p, col: v.col, lin: v.lin, lw: lw, lh: lh, cfg: m.cfg })) } acertaPaginas() }
    function desfaz(uid) { var o = pega(uid), ms = JSON.parse(o.cfgt).membros || [], p = o.pag; itens.remove(acha(uid)); if (sel === uid) sel = ""; soltaMembros(p, ms); salva() }
    function mudaCfg(uid, k, v) { var o = pega(uid); if (!o) return; var c = JSON.parse(o.cfgt); c[k] = v; poe(uid, { cfgt: JSON.stringify(c) }) }
    // personalizar: guarda cfg e, se o estilo mudou, o tamanho dele
    function aplica(uid, cfg, tam) { var o = pega(uid); if (!o) return
        if (tam && o.livre) poe(uid, { lw: tam[0], lh: tam[1] })
        else if (tam) { var cw = casasW(tam[0]), ch = casasH(tam[1]), c = Math.min(o.col, cols - cw), l = Math.min(o.lin, lins - ch), m = encaixe(uid, o.pag, c, l, cw, ch, true)
            if (m) { m.muda.forEach(x => poe(x.uid, { col: x.col, lin: x.lin })); poe(uid, { lw: tam[0], lh: tam[1], col: c, lin: l }) } else cx.aviso("Sem espaço para o tamanho desse estilo: mantive o de antes") }
        if (o.tipo === "grupo") { var antes = JSON.parse(o.cfgt).membros || [], pag = o.pag, saiu; cfg = Object.assign({}, cfg, { membros: Cat.cruza(cfg.estilo || "lado", Cat.arruma(cfg.membros)) }); saiu = Cat.perdidos(antes, Cat.uids(cfg.membros))
            if (cfg.membros.length < 2) { itens.remove(acha(uid)); if (sel === uid) sel = ""; soltaMembros(pag, cfg.membros.concat(saiu)); salva(); return }
            var eraJ = JSON.parse(o.cfgt).estilo === "juntos", temG = cfg.membros.some(m => m.tipo === "grupo")
            poe(uid, { cfgt: JSON.stringify(cfg) }); if (temG && cfg.estilo === "juntos" && !eraJ) poeJuntos(uid, true); soltaMembros(pag, saiu); salva(); return }
        poe(uid, { cfgt: JSON.stringify(cfg) }) }

    // ---- menu de quem foi segurado
    function menu(uid, x, topo, base) {
        var o = pega(uid); if (!o) return
        var l = [], solto = Cat.solto(o.tipo), id = solto && o.tipo === "app" ? JSON.parse(o.cfgt).app : ""
        if (id && raiz.app(id)) l = menuApp.monta(id, "inicio").filter(q => !q || q[1] !== "Adicionar ao início").concat([null])
        if (o.tipo === "pasta") l.push(["folder_open", "Abrir ou dar nome", () => pastaAb.abre(uid)], ["folder_off", "Desfazer a pasta", () => ini.desfazPasta(uid)])
        if (Cat.T[o.tipo].op.length || Cat.T[o.tipo].est.length > 1) l.push(["tune", o.tipo === "grupo" ? "Personalizar o grupo" : "Personalizar", () => pers.abre(uid)])
        // direto no widget de dentro do grupo
        if (o.tipo === "grupo") (JSON.parse(o.cfgt).membros || []).slice(0, 5).forEach((m, i) => { var t = Cat.T[m.tipo]; if (t) l.push([t.icone, "Personalizar " + (m.tipo === "grupo" ? Cat.nomeDe(m).replace("Grupo: ", "") : t.nome), () => pers.abreDentro(uid, i)]) })
        if (!solto) l.push(["library_add", "Agrupar com outro", () => { ini.editando = true; ini.agrupando = uid; cx.aviso("Toque no widget que vai receber este") }])
        if (o.tipo === "grupo" && fundo(o) > 1) { var jt = JSON.parse(o.cfgt).estilo === "juntos"; l.push([jt ? "view_carousel" : "view_agenda", jt ? "Passar um de cada vez" : "Mostrar juntos", () => ini.poeJuntos(uid, !jt)]) }
        if (o.tipo === "grupo") l.push(["layers_clear", "Desfazer o grupo", () => ini.desfaz(uid)])
        l.push([o.fixo ? "lock_open" : "push_pin", o.fixo ? "Soltar do lugar" : "Fixar no lugar", () => ini.poe(uid, { fixo: !o.fixo })])
        l.push([o.livre ? "grid_on" : "grid_off", o.livre ? "Voltar para a grade" : "Soltar da grade", () => ini.solta1(uid, !o.livre)])
        l.push(["open_with", solto ? "Mover" : "Mover e mudar tamanho", () => { if (o.fixo) ini.poe(uid, { fixo: false }); ini.editando = true; if (!solto) ini.sel = uid }])
        if (!o.fixo) for (let m1 of raiz.mons) if (m1.n !== raiz.num) l.push(["desktop_windows", (o.tipo === "app" ? "Passar o ícone" : o.tipo === "pasta" ? "Passar a pasta" : "Passar o widget") + " para o " + m1.nome, () => { ini.paraQual = raiz.casa.telas[m1.n].inicioItem; ini.entrega([uid], "") }])
        l.push(null, ["delete", "Remover do início", () => ini.remove(uid)])
        menuApp.abreCom(l, x, topo, base, id) }
    property string agrupando: ""
    onAgrupandoChanged: if (agrupando) sel = ""
    function tocouEditando(uid) {
        if (agrupando) { var a = agrupando; agrupando = ""; if (podeAgrupar(pega(a), pega(uid))) agrupa(a, uid); else if (a !== uid) cx.aviso("Esses dois não dá para agrupar"); return }
        var o = pega(uid); if (o) sel = sel === uid || Cat.solto(o.tipo) ? "" : uid }

    // ---- desenho
    ListView {
        id: pg; anchors.fill: parent; clip: ini.scale < 1 || abertura.ativa; opacity: org.aberto ? 0 : 1; orientation: ListView.Horizontal; snapMode: ListView.SnapOneItem; highlightRangeMode: ListView.StrictlyEnforceRange; highlightMoveDuration: 280; boundsBehavior: Flickable.DragOverBounds
        interactive: ini.levado === "" && !alcas.mexendo && !ini.presa; model: pgs; cacheBuffer: 20000
        delegate: Item { id: fp; required property int index; required property string app; width: pg.width; height: pg.height
            // dedo: segurar edita. Mouse: arrastar no vazio marca, como no Windows, e o botao direito edita
            MouseArea { anchors.fill: parent; pressAndHoldInterval: 500; acceptedButtons: Qt.LeftButton | Qt.RightButton; property bool rato: false; preventStealing: rato
                onPressed: e => { rato = e.source === Qt.MouseEventNotSynthesized && e.button === Qt.LeftButton && !ini.agrupando; if (rato) selec.comeca(e.x, e.y) }
                onPositionChanged: e => { if (rato) selec.leva(e.x, e.y) }
                onReleased: selec.solta(); onCanceled: selec.solta()
                onPressAndHold: if (!rato) ini.editando = true
                onClicked: e => { if (rato && ini.marcados.length) return; if (e.button === Qt.RightButton) { ini.editando = true; return } ini.sel = ""; ini.agrupando = "" } }
            Loader { anchors.fill: parent; active: op > 0 && !fp.app; property real op: ini.ocupado ? 1 : 0; opacity: op; Behavior on op { NumberAnimation { duration: 180 } }
                sourceComponent: Item { Repeater { model: (ini.cols + 1) * (ini.lins + 1); Rectangle { required property int index; width: 4; height: 4; radius: 2; color: raiz.letra; opacity: .45; x: ini.mx + (index % (ini.cols + 1)) * ini.pw - 2; y: ini.my + Math.floor(index / (ini.cols + 1)) * ini.ph - 2 } } } } }
        Item { id: chao; parent: pg.contentItem; z: 2; x: pg.originX; width: pg.width * pgs.count; height: pg.height
            Rectangle { id: sombra; visible: mao.ok && !mao.grupo && !(mao.o && mao.o.livre); radius: 24; color: "#38FFFFFF"; border.width: 3; border.color: "#D0FFFFFF"
                x: mao.aPag * ini.width + ini.mx + mao.aCol * ini.pw + (mao.aCw * ini.pw - width) / 2; y: ini.my + mao.aLin * ini.ph + (mao.aCh * ini.ph - height) / 2; width: mao.w; height: mao.h
                Behavior on x { enabled: sombra.visible; NumberAnimation { duration: 110 } } Behavior on y { enabled: sombra.visible; NumberAnimation { duration: 110 } } }
            // as paginas de app moram no chao, e nao na pagina: a lista nao desenha a que esta longe, e o organizador precisa da imagem dela
            Repeater { model: pgs; Loader { id: la; required property int index; required property string app; active: !!app; x: index * pg.width; width: pg.width; height: ini.pontosY - 4; sourceComponent: PaginaApp { app: la.app; perto: org.aberto || Math.abs(la.x - ini.rolou) < pg.width - 4 } } }
            Repeater { id: reps; model: itens; ItemGrade {} }
            Alcas { id: alcas; z: 8 } } }
    Selecao { id: selec }
    // roda do mouse: uma pagina por vez (lista que rola dentro de um widget rola antes)
    WheelHandler { acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad; enabled: ini.levado === "" && !org.aberto && !galeria.aberta && !pers.aberta
        property double ate: 0
        onWheel: e => { var d = e.angleDelta.y || e.angleDelta.x; if (!d || Date.now() < ate) return; ate = Date.now() + 280; pg.currentIndex = Math.max(0, Math.min(pg.count - 1, pg.currentIndex + (d < 0 ? 1 : -1))) } }
    Mao { id: mao }
    readonly property var pastaItem: pastaAb
    function itemDe(uid) { for (var i = 0; i < reps.count; i++) { var o = reps.itemAt(i); if (o && o.uid === uid) return o } return null }
    readonly property var maoItem: mao
    readonly property var chaoItem: chao
    readonly property var listaPg: pg
    readonly property real rolou: pg.contentX - pg.originX      // o Qt muda o ponto zero da lista quando ela e refeita: nunca usar o contentX sozinho

    Pontos { anchors.horizontalCenter: parent.horizontalCenter; y: ini.pontosY; visible: pgs.count > 1 && !barraEd.visible && !org.aberto }
    Organiza { id: org }
    BarraEdicao { id: barraEd }
    PastaAberta { id: pastaAb; z: 19 }
    Galeria { id: galeria; z: 20 }
    Personaliza { id: pers; z: 21 }
    function abreGaleria(s) { galeria.abre(s || "") }
    readonly property var galeriaItem: galeria
    readonly property var persItem: pers
}
