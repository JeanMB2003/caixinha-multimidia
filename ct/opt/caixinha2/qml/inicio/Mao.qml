import QtQuick
import "../widgets/Catalogo.js" as Cat
import "../monitores/monitores.js" as Mon
// o widget no dedo: onde cai, com quem agrupa, troca de pagina na borda
QtObject {
    id: m
    property string uid: ini.levado
    property real x0; property real y0         // canto do widget, contado no chao (todas as paginas)
    property real w; property real h
    property real x00; property real y00       // de onde saiu
    property int ox; property int oy           // fora da grade: sobra em relacao a casa
    property real dx; property real dy
    property real px; property real py         // dedo, na tela
    property bool andou: false
    property bool fora: false                  // em cima do "remover"
    property string lixeira: ""                // o icone da Lixeira embaixo do dedo: soltar ali tambem remove
    property point bocal: Qt.point(0, 0)       // para onde o removido e puxado
    property bool naBarra: false
    property bool ok: false
    property string grupo: ""
    property string talvez: ""
    property int aPag; property int aCol; property int aLin; property int aCw; property int aCh
    property var muda: []
    property int pCol; property int pLin       // casa pedida pelo dedo (a que vale pode ser a do vizinho)
    property var previa: ({})                  // uid -> casa: os outros abrem caminho antes de soltar
    property Timer mostra: Timer { interval: 170; onTriggered: { var p = {}; if (m.ok && !m.talvez) m.muda.forEach(x => p[x.uid] = x); m.previa = p } }
    function limpa() { mostra.stop(); previa = {} }
    property var o: null
    function pega(it, x, y) {
        o = ini.pega(it.uid); w = it.lw; h = it.lh; x0 = it.casaX; y0 = it.casaY; x00 = x0; y00 = y0; if (ini.marcados.indexOf(it.uid) < 0) ini.marcados = []
        dx = x + ini.rolou - x0; dy = y - y0; px = x; py = y; andou = false; fora = false; ok = false; grupo = ""; talvez = ""; naBarra = false
        aCw = ini.casasW(w); aCh = ini.casasH(h); menuApp.aberto = false; ini.sel = ""; ini.levado = it.uid }
    // ---- de um monitor para o outro, como o app em Arrasto.qml: o toque continua sendo daqui, e a mao de la mostra um igual e decide onde cai.
    // O daqui so sai depois de o de la estar gravado (Inicio.qml, entrega)
    property bool la: false              // o que foi pego aqui esta sendo levado pela mao de la
    property string chegando: ""         // o que veio do outro monitor e ainda esta no dedo: nao se grava
    property bool tapado: false          // a tela inicial de la esta coberta
    readonly property var aqui: raiz.meu
    function atravessa(x, y) {
        tapado = false; if (ini.novoDaPasta || chegando) return false
        var gx = x + aqui.x, gy = y + aqui.y, n = Mon.monitorEm(raiz.mons, gx, gy), alvo1 = n && n.n !== raiz.num ? raiz.casa.telas[n.n].inicioItem : null
        if (alvo1 && ini.outro !== alvo1) { if (la && ini.outro) ini.outro.maoItem.devolve(); la = false; ini.paraQual = alvo1 }
        var d = ini.outro; if (!d) { la = false; return false }
        var b = d.maoItem.aqui
        if (n ? n.n === raiz.num : !la) { if (la) { la = false; d.maoItem.devolve() } return false }
        if (!la) { if (!d.recebendo) { tapado = true; return false }
            limpa(); borda.stop(); lado = 0; poeTalvez(""); ok = false; fora = false; lixeira = ""; naBarra = false; raiz.barraItem.abreEspaco(-1); x0 = x00; y0 = y00; la = true
            d.maoItem.recebe(o, gx - b.x, gy - b.y, dx / w, dy / h) }
        d.maoItem.leva(gx - b.x, gy - b.y); return true }
    function recebe(q, x, y, fx, fy) { raiz.fechaPaineis(); var l = ini.vindo(q); chegando = l.uid; ini.model.append(l); pega(ini.itemDe(l.uid), x, y); dx = w * fx; dy = h * fy }
    function devolve() { larga() }
    function soltaLa() {
        var d = ini.outro, u = ini.levado, l = ini.marcados.indexOf(u) >= 0 ? [u].concat(ini.marcados.filter(x => x !== u)) : [u]; la = false
        var novo = d ? d.maoItem.soltaDeFora() : ""; larga(); if (novo) ini.entrega(l, novo) }
    // "" = nao ficou aqui, e continua onde estava
    function soltaDeFora() {
        var u = chegando, g = grupo; if (!u) return ""
        if (naBarra) { raiz.barraItem.recebe(JSON.parse(o.cfgt).app); larga(); return "" }
        if (g) { chegando = ""; larga(); ini.agrupa(u, g); if (!ini.pega(u)) return g; ini.tiraQuieto(u); return "" }
        if (!ok) { cx.aviso("Não cabe nesta página: ficou onde estava"); larga(); return "" }
        muda.forEach(x => ini.poe(x.uid, { col: x.col, lin: x.lin })); ini.poe(u, o.livre ? { pag: aPag, col: aCol, lin: aLin, dx: ox, dy: oy } : { pag: aPag, col: aCol, lin: aLin })
        var pg = aPag; chegando = ""; larga(); ini.listaPg.currentIndex = pg; return u }
    // app puxado de dentro de uma pasta: nasce na tela ja no dedo
    function pegaNovo(id, x, y) { var u = ini.novoUid(), e = Cat.estilo("app", ""), p = ini.pagina; ini.novoDaPasta = u; ini.model.append(ini.linha({ uid: u, tipo: "app", pag: p, col: 0, lin: 0, lw: e[3], lh: e[4], cfg: { app: id } })); pega(ini.itemDe(u), x, y); dx = w / 2; dy = h / 2; leva(x, y) }
    function leva(x, y) { andou = true; if (atravessa(x, y)) return; px = x; py = y; segue() }
    function segue() {
        x0 = px + ini.rolou - dx; y0 = py - dy
        fora = py < 64 && !chegando; var lx = "", pg0 = Math.round(ini.rolou / ini.width)
        if (!fora && !chegando) for (var k = 0; k < ini.model.count; k++) { var z = ini.model.get(k); if (z.tipo !== "app" || z.pag !== pg0 || z.uid === ini.levado || JSON.parse(z.cfgt).app !== "lixeira") continue; var zi = ini.itemDe(z.uid); if (zi && Math.hypot(px + ini.rolou - zi.x - zi.width / 2, py - zi.y - zi.height * .4) < 40) { lx = z.uid; bocal = Qt.point(zi.x + zi.width / 2 - ini.rolou, zi.y + zi.height * .4) } }
        if (fora) bocal = Qt.point(ini.width / 2, 36)
        lixeira = lx; if (lx) fora = true
        var ap = o && o.tipo === "app"; naBarra = !!ap && py > ini.height - 78 && !ini.editando
        raiz.barraItem.abreEspaco(naBarra ? px : -1)
        // borda: outra pagina
        var b = px < 26 ? -1 : px > ini.width - 26 ? 1 : 0; if (b !== lado) { lado = b; if (b) borda.restart(); else borda.stop() }
        if (fora || naBarra) { ok = false; limpa(); poeTalvez(""); return }
        var pag = Math.max(0, Math.min(ini.listaPg.count - 1, Math.round(ini.rolou / ini.width))), cx0 = pag * ini.width + ini.mx
        var c = Math.max(0, Math.min(ini.cols - aCw, Math.round((x0 - cx0 - (aCw * ini.pw - w) / 2) / ini.pw))), l = Math.max(0, Math.min(ini.lins - aCh, Math.round((y0 - ini.my - (aCh * ini.ph - h) / 2) / ini.ph)))
        var livre = !!o && o.livre; ox = Math.round(x0 - cx0 - c * ini.pw - (aCw * ini.pw - w) / 2); oy = Math.round(y0 - ini.my - l * ini.ph - (aCh * ini.ph - h) / 2)
        // dedo no miolo de outro widget: agrupar. App em cima de app: pasta
        var gx = px + pag * ini.width, t = ""
        var junto = ini.marcados.length > 1, app = !!o && o.tipo === "app"; if (o && !junto && (app || (!Cat.solto(o.tipo)))) for (var i = 0; i < ini.model.count; i++) { var q = ini.model.get(i); if (q.pag !== pag || !ini.podeAgrupar(o, q)) continue; var r = ini.itemDe(q.uid)
            if (app) { if (Math.hypot(x0 + w / 2 - r.x - r.width / 2, y0 + h / 2 - r.y - r.height / 2) < 34) { t = q.uid; break } continue }
            if (Math.abs(gx - r.x - r.width / 2) < r.width * .28 && Math.abs(py - r.y - r.height / 2) < r.height * .3) { t = q.uid; break } }
        poeTalvez(t); if (t) limpa()
        if (ini.appDa(pag)) { ok = false; limpa(); return }      // pagina de um app: nada entra
        if (livre) { limpa(); muda = []; aPag = pag; aCol = c; aLin = l; ok = true; return }
        if (ok && pag === aPag && c === pCol && l === pLin) { if (!t && muda.length && !Object.keys(previa).length && !mostra.running) mostra.restart(); return }
        pCol = c; pLin = l; mostra.restart()
        var en = ini.encaixe(ini.levado, pag, c, l, aCw, aCh)
        if (en) { c = en.col; l = en.lin; muda = en.muda } else { var v = ini.vaga(ini.naPagina(pag, ini.levado), aCw, aCh, c, l); if (!v) { ok = false; limpa(); return } c = v.col; l = v.lin; muda = [] }
        aPag = pag; aCol = c; aLin = l; ok = true }
    property int lado: 0
    function poeTalvez(t) { if (t === talvez) return; talvez = t; grupo = ""; if (t) demora.restart(); else demora.stop() }
    property Timer demora: Timer { interval: m.o && m.o.tipo === "app" ? 220 : 420; onTriggered: m.grupo = m.talvez }
    property Timer borda: Timer { interval: 600; repeat: true; onTriggered: { var n = ini.listaPg.currentIndex + m.lado; if (ini.levado && n >= 0 && n < ini.listaPg.count) ini.listaPg.currentIndex = n } }
    property Connections c: Connections { target: ini; function onRolouChanged() { if (ini.levado !== "" && m.andou && !m.la) m.segue() } function onOutroChanged() { if (ini.outro) return; m.la = false; if (m.chegando) m.larga() } }      // o outro monitor foi tirado no meio
    function larga() { la = false; if (chegando) { ini.tiraQuieto(chegando); chegando = "" } if (ini.novoDaPasta) { var n = ini.pega(ini.novoDaPasta); if (n && !guardou) ini.remove1(ini.novoDaPasta); if (!guardou) ini.novoDaPasta = "" } guardou = false; borda.stop(); demora.stop(); lado = 0; talvez = ""; grupo = ""; ok = false; fora = false; lixeira = ""; limpa(); raiz.barraItem.abreEspaco(-1); ini.levado = ""; andou = false }
    function solta() {
        var u = ini.levado, a = andou
        if (!u) return
        if (!a) return larga()
        if (la) return soltaLa()
        if (tapado) { cx.aviso("Mostre a tela inicial do outro monitor para soltar lá"); return larga() }
        if (fora) { guardou = true; var ms = ini.marcados.indexOf(u) >= 0 ? ini.marcados : [u], bx = bocal.x, by = bocal.y; ms.forEach(x => ini.remove(x, bx, by)); larga(); ini.marcados = []; return }
        if (naBarra) { var id = JSON.parse(o.cfgt).app; raiz.barraItem.recebe(id); return larga() }     // vindo da pasta, continua nela
        if (grupo) { var g = grupo; guardou = true; larga(); return ini.agrupa(u, g) }
        if (ok) { muda.forEach(x => ini.poe(x.uid, { col: x.col, lin: x.lin })); var dp = aPag - o.pag, dc = aCol - o.col, dl = aLin - o.lin; ini.poe(u, o.livre ? { pag: aPag, col: aCol, lin: aLin, dx: ox, dy: oy } : { pag: aPag, col: aCol, lin: aLin }); guardou = true; var pg = aPag; larga(); if (ini.marcados.indexOf(u) >= 0) ini.levaMarcados(u, dp, dc, dl); ini.listaPg.currentIndex = pg; return } cx.aviso(ini.appDa(ini.pagina) ? "Esta página é do app " + raiz.nomeApp(ini.appDa(ini.pagina)) : "Não cabe aqui: algum widget está fixo ou a página está cheia")
        larga() }
    property bool guardou: false               // o app que saiu da pasta achou lugar
    function desiste() { if (la && ini.outro) ini.outro.maoItem.devolve(); larga() }
}
