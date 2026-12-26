// node testa_monitores.js   (sem caixinha, sem rede, sem instalar nada)
const fs = require("fs"), vm = require("vm"), path = require("path"), A = require("assert")
const M = {}; vm.createContext(M); vm.runInContext(fs.readFileSync(path.join(__dirname, "../ct/opt/caixinha2/qml/monitores/monitores.js"), "utf8"), M)
const J = x => x === undefined ? x : JSON.parse(JSON.stringify(x)), igual = (a, b) => A.deepStrictEqual(J(a), J(b))
let n = 0; const t = (nome, f) => { f(); n++; console.log("ok  " + nome) }

const sala = { id: "sala", w: 720, h: 1280, x: 0, y: 0 }, mesa = { id: "mesa", w: 1706, h: 720, x: 720, y: 280 }
const dois = () => M.novo([sala, mesa], "sala"), g1 = { mon: "sala", x: 60, y: 130, w: 600, h: 700, on: true, z: 1, max: null }
const com = (e, uid, g) => { e = J(e); e.soltas[uid] = { ...g }; return e }

t("tamanho em pontos: 16:9 igual ao de hoje (giro.py)", () => {
    for (const esc of [60, 70, 80, 90, 100, 110, 130]) { const w = Math.round(1280 * 100 / esc / 32) * 32, h = Math.floor(w * 9 / 16)
        igual(M.pontos(1920, 1080, 270, esc), { w: h, h: w }); igual(M.pontos(1920, 1080, 0, esc), { w, h }); igual(M.pontos(3840, 2160, 0, esc), { w, h }) } })
t("tamanho em pontos: monitor largo usa a tela toda", () => { igual(M.pontos(2560, 1080, 0, 100), { w: 1706, h: 720 }); igual(M.pontos(1920, 1200, 0, 100), { w: 1152, h: 720 }); igual(M.pontos(2560, 1080, 90, 100), { w: 720, h: 1706 }) })
t("mesa: sobreposta, solta ou repetida nao vale e vira lado a lado", () => {
    A(M.mesaValida([sala, mesa])); A(!M.mesaValida([sala, { ...mesa, x: 700 }])); A(!M.mesaValida([sala, { ...mesa, x: 900 }])); A(!M.mesaValida([sala, sala])); A(!M.mesaValida([]))
    igual(M.mesa([sala, { ...mesa, x: 5000 }]).map(m => m.x), [0, 720]) })
t("em qual monitor esta um ponto e uma janela", () => {
    const m = [sala, mesa]; A.equal(M.monitorEm(m, 719, 500).id, "sala"); A.equal(M.monitorEm(m, 720, 500).id, "mesa"); A.equal(M.monitorEm(m, 900, 10), null)
    A.equal(M.monitorDe(m, { x: 600, y: 400, w: 200, h: 200 }).id, "sala"); A.equal(M.monitorDe(m, { x: 660, y: 400, w: 200, h: 200 }).id, "mesa")
    for (const q of ["sala", "mesa"]) A.equal(M.monitorDe(m, { x: 620, y: 400, w: 200, h: 200 }, q).id, q)      // metade em cada: nao fica pulando
    A.equal(M.monitorDe(m, { x: 9000, y: 9000, w: 10, h: 10 }).id, "mesa") })
t("mouse atravessa na mesma altura, e fora da altura do vizinho entra pela ponta", () => {
    const m = [sala, mesa]; igual(M.ponteiro(m, "sala", 730, 500), { mon: "mesa", x: 10, y: 220 }); igual(M.ponteiro(m, "mesa", -5, 220), { mon: "sala", x: 715, y: 500 })
    igual(M.ponteiro(m, "sala", 730, 20), { mon: "mesa", x: 10, y: 0 }); igual(M.ponteiro(m, "sala", -30, 500), { mon: "sala", x: 0, y: 500 }) })
t("dedo: encostar na borda, esperar e soltar passa a janela", () => {
    const e = com(dois(), 7, g1); let r = { arrasto: M.pega(e, 7, 300, 150, true) }
    r = M.leva(e, r.arrasto, "sala", 710, 600, 0); A.equal(r.arrasto.alvo, "")
    r = M.leva(e, r.arrasto, "sala", 715, 600, 200); A.equal(r.arrasto.alvo, "")
    r = M.leva(e, r.arrasto, "sala", 719, 600, 260); A.equal(r.arrasto.alvo, "mesa")
    const f = M.solta(e, r.arrasto, r.g), g = f.soltas[7]; A.equal(g.mon, "mesa"); A.equal(g.x, 0); A(g.y >= 0 && g.y + g.h <= 720 - 84); A.equal(g.w, 600); A.equal(e.soltas[7].mon, "sala") })
t("dedo: voltar da borda desiste; passar rapido por ela nao troca", () => {
    const e = com(dois(), 7, g1); let r = M.leva(e, M.pega(e, 7, 300, 150, true), "sala", 715, 600, 0); r = M.leva(e, r.arrasto, "sala", 715, 600, 400); A.equal(r.arrasto.alvo, "mesa")
    r = M.leva(e, r.arrasto, "sala", 500, 600, 450); A.equal(r.arrasto.alvo, ""); const f = M.solta(e, r.arrasto, r.g); A.equal(f.soltas[7].mon, "sala"); A.equal(f.soltas[7].x, 260) })
t("dedo: borda sem vizinho nunca troca", () => { const e = com(dois(), 7, g1); let r = { arrasto: M.pega(e, 7, 300, 150, true) }; for (let i = 0; i < 20; i++) r = M.leva(e, r.arrasto, "sala", 3, 600, i * 100); A.equal(r.arrasto.alvo, "") })
t("mouse: a janela muda na hora e continua embaixo do ponteiro", () => {
    const e = com(dois(), 7, g1), a = M.pega(e, 7, 360, 150, false); let r = M.leva(e, a, "mesa", 400, 100, 0); A.equal(r.arrasto.alvo, "mesa"); A.equal(r.g.mon, "mesa"); A(400 >= r.g.x && 400 <= r.g.x + r.g.w); A.equal(r.g.x, 100); A.equal(r.g.y, 80)
    r = M.leva(e, r.arrasto, "sala", 360, 150, 50); igual([r.g.mon, r.g.x, r.g.y, r.g.w, r.g.h], ["sala", 60, 130, 600, 700])      // foi e voltou: tamanho de antes
    A.equal(M.solta(e, r.arrasto, r.g).soltas[7].mon, "sala") })
t("janela maior que o outro monitor encolhe para caber, aumentada continua aumentada", () => {
    const g = M.cabeEm({ mon: "mesa", x: 0, y: 0, w: 1500, h: 600, max: null }, mesa, sala); A(g.w <= 700 && g.h === 600)
    const x = M.cabeEm({ mon: "sala", x: 0, y: 0, w: 720, h: 1196, max: { x: 60, y: 130, w: 600, h: 700 } }, sala, mesa); igual([x.w, x.h], [1706, 636]); A(x.max.h <= 630) })
t("mandar para o outro monitor: cheia, metade e janela", () => {
    let e = M.poe(M.poe(dois(), 1, "sala", "cheia"), 2, "mesa", "cheia"); igual([M.lugarDe(e, 1), M.lugarDe(e, 2)], [{ mon: "sala", onde: "cheia" }, { mon: "mesa", onde: "cheia" }])
    e = M.poe(e, 1, "mesa", "cima"); igual([e.telas.sala.a, e.telas.mesa.a, e.telas.mesa.b], [0, 1, 2])
    e = M.poe(e, 2, "sala", "cheia"); igual([e.telas.mesa.a, e.telas.mesa.dividida, e.telas.sala.a], [1, false, 2]) })
t("monitor some e volta: tudo no lugar de antes", () => {
    let e = M.poe(M.poe(M.poe(dois(), 1, "sala", "cheia"), 2, "mesa", "cima"), 3, "mesa", "baixo"); e = com(e, 4, { ...g1, mon: "mesa", x: 900, y: 40, w: 500, h: 500 }); e.telas.mesa.corte = 600
    const f = M.sumiu(e, "mesa"); igual([M.lugarDe(f, 1).onde, M.lugarDe(f, 2).onde, M.lugarDe(f, 3).onde, M.lugarDe(f, 4)], ["cheia", "min", "min", { mon: "sala", onde: "janela" }])
    const v = M.voltou(f, mesa); igual(v.telas, e.telas); igual(v.soltas, e.soltas); igual(v.casa, {}) })
t("voltou em outra resolucao ou girado: cabe no tamanho novo", () => { let e = com(M.poe(M.poe(dois(), 2, "mesa", "cima"), 3, "mesa", "baixo"), 4, { ...g1, mon: "mesa", x: 1100, y: 10 }), v = M.voltou(M.sumiu(e, "mesa"), { ...mesa, w: 720, h: 1280, y: 0 })
    igual([v.telas.mesa.a, v.telas.mesa.b, v.telas.mesa.corte], [2, 3, 640]); A(v.soltas[4].x + v.soltas[4].w <= 720) })
t("tela que ficou livre assume o que estava na outra", () => { const e = M.poe(M.poe(dois(), 2, "mesa", "cima"), 3, "mesa", "baixo"), f = M.sumiu(e, "mesa"); igual([f.telas.sala.a, f.telas.sala.b, f.telas.sala.corte], [2, 3, 640]); igual(M.voltou(f, mesa).telas, e.telas) })
t("o que a pessoa mexeu ou fechou enquanto isso nao volta", () => {
    let e = com(com(dois(), 4, { ...g1, mon: "mesa" }), 5, { ...g1, mon: "mesa" }); e = M.poe(e, 6, "mesa", "cheia"); let f = M.sumiu(e, "mesa")
    f = M.poe(f, 4, "sala", "janela"); f = M.fechou(f, 6); const v = M.voltou(f, mesa); igual([v.soltas[4].mon, v.soltas[5].mon, v.telas.mesa.a], ["sala", "mesa", 0]) })
t("o principal some: o outro assume e devolve depois", () => { const f = M.sumiu(dois(), "sala"); A.equal(f.principal, "mesa"); A.equal(M.voltou(f, sala).principal, "sala") })
t("o ultimo monitor nunca some das contas", () => { const e = M.novo([sala], "sala"); A.strictEqual(M.sumiu(e, "sala"), e); A.strictEqual(M.sumiu(e, "outro"), e) })
t("arrumacao guardada por conjunto de monitores; arquivo ruim nao derruba", () => {
    const e = M.novo([{ ...sala, x: 1706, y: 0 }, { ...mesa, x: 0, y: 100 }], "mesa"), s = M.guarda({}, e), r = M.carrega(J(s), [sala, mesa]); igual(r.mons.map(m => [m.id, m.x, m.y]), [["sala", 1706, 0], ["mesa", 0, 100]]); A.equal(r.principal, "mesa")
    for (const ruim of [null, {}, { "mesa+sala": 3 }, { "mesa+sala": { mons: [null] } }, { "mesa+sala": { mons: [{ id: "sala", x: 0, y: 0 }, { id: "mesa", x: 0, y: 0 }] } }]) igual(M.carrega(ruim, [sala, mesa]).mons.map(m => m.x), [0, 720])
    A.equal(M.carrega(s, [sala]).mons.length, 1) })
t("com um monitor so: arrastar da sempre a conta de hoje (2.000 sorteios)", () => {
    const e = com(M.novo([sala], "sala"), 7, g1), par = v => Math.round(v / 2) * 2
    for (let i = 0; i < 2000; i++) { const x = Math.random() * 720, y = Math.random() * 1280, dedo = i % 2 === 0; let r = M.leva(e, M.pega(e, 7, 300, 150, dedo), "sala", x, y, 0); r = M.leva(e, r.arrasto, "sala", x, y, 9999)
        const g = M.solta(e, r.arrasto, r.g).soltas[7]; igual([g.mon, g.x, g.y, g.w, g.h], ["sala", par(Math.max(80 - 600, Math.min(640, 60 + x - 300))), par(Math.max(0, Math.min(1130, 130 + y - 150))), 600, 700]) } })
t("3 monitores, 40.000 mexidas sorteadas: ninguem some, duplica ou fica fora de alcance", () => {
    let s = 12345; const rnd = k => (s = (s * 1103515245 + 12345) % 2147483648) % k
    const tres = [sala, mesa, { id: "tv", w: 1280, h: 720, x: 2426, y: 280 }]; let e = M.novo(tres, "sala"); const uids = [1, 2, 3, 4, 5]
    for (let i = 0; i < 40000; i++) { const u = uids[rnd(5)], m = e.mons[rnd(e.mons.length)].id, q = rnd(6)
        if (q < 3) e = M.poe(e, u, m, ["cheia", "cima", "baixo", "min", "janela"][rnd(5)], { ...g1, mon: m, w: 340 + rnd(400), h: 300 + rnd(400) })
        else if (q === 3) e = M.sumiu(e, m); else if (q === 4) e = M.voltou(e, tres[rnd(3)]); else e = M.fechou(e, u)
        const ids = e.mons.map(x => x.id); A(M.mesaValida(e.mons)); A(ids.includes(e.principal)); igual(Object.keys(e.telas).sort(), [...ids].sort())
        const vistos = []; for (const id of ids) { const k = e.telas[id]; if (k.a) vistos.push(k.a); if (k.b) { A(k.dividida); vistos.push(k.b) } }
        for (const k in e.soltas) { const g = e.soltas[k], mm = M.mon(e.mons, g.mon); A(mm, "janela em monitor que nao existe"); if (g.on) vistos.push(+k); A(g.x + g.w >= 80 && g.x <= mm.w - 80 && g.y >= 0 && g.y <= mm.h - 150, JSON.stringify(g)) }
        A.equal(new Set(vistos).size, vistos.length, "app em dois lugares") } })
// ---- parte 1: a mesma janela em duas telas. A caixinha fica em 0,0
const cx = { id: "sala", w: 720, h: 1280, x: 0, y: 0 }, lg = { id: "mesa", w: 1706, h: 720, x: 720, y: 0 }, G = (x, y, w, h, max) => ({ x, y, w: w || 600, h: h || 640, on: true, z: 1, max: max || null })
t("titulo com um monitor so: a mesma conta de sempre", () => { for (let i = 0; i < 2000; i++) { const x = Math.random() * 4000 - 2000, y = Math.random() * 4000 - 2000, g = M.prendeMesa([cx], G(x, y)); igual([g.x, g.y], [Math.max(-520, Math.min(640, x)), Math.max(0, Math.min(1130, y))]) } })
t("titulo com dois: atravessa sem pulo, para no meio e nao se perde no canto sem vizinho", () => {
    for (let x = 0; x <= 2346; x += 2) { const g = M.prendeMesa([cx, lg], G(x, 100)); igual([g.x, g.y], [x, 100]) }
    igual(M.prendeMesa([cx, lg], G(9999, 100)).x, 2346); igual(M.prendeMesa([cx, lg], G(2000, 900)).y, 570); igual(M.prendeMesa([cx, lg], G(700, 1000)).x, 640); igual(M.prendeMesa([cx, lg], G(300, 1100)).y, 1100) })
t("puxar a borda: igual a antes com um so, e certo com o outro a esquerda ou acima", () => {
    igual(M.puxa([cx], G(60, 130), 1, 1, 50, 60, 340, 300), { w: 650, h: 700 }); igual(M.puxa([cx], G(60, 130), 1, 0, 900, 0, 340, 300), { w: 660 }); igual(M.puxa([cx], G(60, 130), 1, 0, -900, 0, 500, 300), { w: 500 }); igual(M.puxa([cx], G(60, 130), -1, 0, -900, 0, 340, 300), { x: 0, w: 660 })
    const e = { ...lg, w: 2560, h: 1080, x: -2560, y: 200 }, g = G(-2300, 294); igual(M.puxa([cx, e], g, 1, 0, 160, 0, 500, 300), { w: 760 }); igual(M.puxa([cx, e], g, -1, 0, -80, 0, 500, 300), { x: -2380, w: 680 }); igual(M.puxa([cx, e], g, -1, 0, -900, 0, 500, 300), { x: -2560, w: 860 })
    const c = { ...lg, x: 0, y: -720 }; igual(M.puxa([cx, c], G(100, -600, 600, 400), 0, -1, 0, -300, 500, 300), { y: -720, h: 520 }) })
t("soltar: no meio fica como esta; inteira do outro lado encolhe so o que nao cabe", () => {
    const meio = G(420, 0, 600, 1100); igual(M.assenta([cx, lg], meio), meio); const d = M.assenta([cx, lg], G(900, 40, 600, 1100)); igual([d.w, d.h, d.y], [600, 630, 40]); igual(M.assenta([cx, lg], G(60, 60)), G(60, 60)) })
t("a mesa muda: a janela acompanha o monitor dela, inclusive o tamanho guardado do aumentar", () => {
    const lg2 = { ...lg, x: -1706 }, g = M.remonta([cx, lg], [cx, lg2], G(820, 40, 600, 600, { x: 900, y: 10, w: 500, h: 500 })); igual([g.x, g.max.x], [820 - 2426, 900 - 2426]); igual(M.remonta([cx, lg], [cx, lg2], G(60, 60)), G(60, 60)) })
t("o segundo some: tudo volta inteiro para a caixinha; o que ja era dela nao mexe", () => {
    for (const g of [G(1500, 60), G(500, 60), G(300, 60), G(2300, 500, 1200, 600)]) { const r = M.remonta([cx, lg], [cx], g); A(r.x >= 0 && r.x + r.w <= 720 && r.y >= 0 && r.y + r.h <= 1280 - 84, JSON.stringify(r)); A(!("mon" in r)) }
    igual(M.remonta([cx, lg], [cx], G(-300, 900)), G(-300, 900)); igual(M.remonta([cx], [cx, lg], G(60, 60)), G(60, 60)) })
t("mandar pelo menu: mesmo tamanho se couber, vai e volta", () => { const a = M.muda(G(60, 130), cx, lg); A(a.x >= 720 && a.x + a.w <= 2426 && a.y + a.h <= 636, JSON.stringify(a)); const b = M.muda(a, lg, cx); A(b.x >= 0 && b.x + b.w <= 720) })
t("o segundo volta: a janela que ninguem mexeu volta para la, e a mexida fica; outro monitor nao recebe nada", () => {
    const m2 = { ...lg, chave: "LG" }, antes = { 1: G(1500, 60), 2: G(1000, 40, 700, 500), 3: G(60, 60), 4: G(720, 0, 1706, 636, { x: 900, y: 40, w: 800, h: 500 }) }, d = {}; for (const k in antes) d[k] = M.remonta([cx, m2], [cx], antes[k])
    const l = M.lembra([cx, m2], m2, antes, d); igual(Object.keys(l.js), ["1", "2", "4"]); d[2] = { ...d[2], x: d[2].x + 20 }; d[1] = { ...d[1], on: false, z: 9 }
    const r = M.devolve(l, [cx, m2], d); igual(r[1], { ...antes[1], on: false, z: 9 }); igual(r[2], d[2]); igual(r[3], antes[3]); igual(r[4], antes[4])
    igual(M.devolve(l, [cx, { ...m2, chave: "outro" }], d), d); const v = M.devolve(l, [cx, { ...m2, x: -1706 }], d); igual(v[1].x, 1500 - 2426) })
t("arrastar a janela que enche o monitor: volta ao tamanho de antes, embaixo do ponteiro", () => {
    const g = G(720, 0, 1706, 636, { x: 900, y: 40, w: 600, h: 500 }), px = 720 + 853, d = M.desenche(g, px); igual([d.w, d.h], [600, 500]); igual(px - (g.x + d.dx), 300) })
t("app novo no segundo monitor cabe inteiro, em qualquer orientacao e tamanho", () => {
    for (const [pw, ph] of [[2560, 1080], [1920, 1080], [1280, 1024], [3840, 2160]]) for (const giro of [0, 90, 270]) for (const tam of [60, 67, 100, 130]) for (let i = 0; i < 4; i++) {
        const m = { x: 720, y: -200, ...M.pontos(pw, ph, giro, tam) }, g = M.abreEm(m, i); A(g.x >= m.x && g.x + g.w <= m.x + m.w && g.y >= m.y && g.y + g.h <= m.y + m.h - 84 && g.w >= 300 && g.h >= 300, JSON.stringify([m, g])) } })
t("janela da caixinha mandada para o ultrawide na vertical (720 de largura) e de volta: sempre inteira", () => {
    const v = { id: "mesa", x: 720, y: 0, ...M.pontos(2560, 1080, 90, 100) }; igual([v.w, v.h], [720, 1706])
    for (const g of [G(60, 130), G(0, 0, 700, 1190), G(100, 300, 340, 300)]) { const a = M.muda(g, cx, v); A(a.x >= 720 && a.x + a.w <= 1440 && a.y >= 0 && a.y + a.h <= 1706 - 84, JSON.stringify(a)); const b = M.muda(a, v, cx); A(b.x >= 0 && b.x + b.w <= 720 && b.y + b.h <= 1196) }
    const larga = M.remonta([cx, lg], [cx, v], G(900, 20, 1200, 600)); A(larga.x >= 720 && larga.x + larga.w <= 1440, JSON.stringify(larga)) })
t("pagina da caixinha solta no meio: inteira em quem tem a maior parte; dentro de um so nao mexe", () => {
    const a = M.inteira([cx, lg], G(500, 100)), b = M.inteira([cx, lg], G(300, 100)), c = G(60, 130), d = G(900, 300, 960, 700); A(a.x >= 720 && a.x + a.w <= lg.x + lg.w, JSON.stringify(a)); A(b.x >= 0 && b.x + b.w <= 720, JSON.stringify(b)); igual(M.inteira([cx, lg], c), c); igual(M.inteira([cx, lg], d), d)
    const m = Object.assign(G(720, 0), { max: { x: 1, y: 1, w: 2, h: 2 } }); igual(M.inteira([cx, lg], m), m) })
t("sair da tela cheia volta ao lugar, tamanho e aumentado de antes", () => {
    const g = G(800, 40); igual(M.semTela(g), g); const mx = { x: 1, y: 2, w: 400, h: 400 }
    const r = M.semTela({ ...g, x: 720, y: 0, w: 1706, h: 720, max: null, tela: { x: 800, y: 40, w: 600, h: 600, max: mx } }); igual([r.x, r.y, r.w, r.h, r.max, r.tela], [800, 40, 600, 600, mx, null]) })
t("encaixe nas beiradas, igual em todos; onde os monitores se encostam, so parado (emenda)", () => {
    const e = { ...lg, w: 2560, h: 1080, x: -2560, y: 200 }, B = (x, y, m = e) => { const r = M.beira([cx, m], x, y); return r && r.lado + (r.emenda ? "?" : "") }
    igual([B(-1000, 201), B(-2560, 700), B(-1, 700), B(-1, 201), B(-1000, 700), B(300, 0), B(0, 700), B(-40, 700)], ["cheia", "cima", "baixo?", "baixo?", null, "cima", "cheia?", null])
    const d = { ...lg, x: 720, y: 0 }; igual([B(720, 300, d), B(720 + d.w - 1, 300, d), B(900, 0, d)], ["cima?", "baixo", "cheia"])
    const alto = { ...lg, w: 720, h: 1706, x: 720, y: 0 }; igual([B(721, 1000, alto), B(721, 1400, alto)], ["cheia?", "cheia"]) })
t("tela cheia: enche o monitor, lembra o tamanho solto e volta", () => {
    const e = { ...lg, w: 2560, h: 1080, x: -2560, y: 200 }, g = G(-2000, 300), mx = { x: -2500, y: 210, w: 500, h: 400 }
    const c = M.comTela(g, e, true), r = M.semTela(c); igual([c.x, c.y, c.w, c.h, c.max], [-2560, 200, 2560, 1080, null]); igual([r.x, r.y, r.w, r.h, r.max, r.tela], [g.x, g.y, g.w, g.h, null, null])
    const v = M.semTela(M.comTela({ ...g, max: mx }, e, false)); igual([v.x, v.w, v.max], [g.x, g.w, mx]) })
t("papel animado para quando as janelas, juntas, escondem o monitor", () => {
    const e = { ...lg, w: 2560, h: 1080, x: -2560, y: 200 }, r = { x: e.x, y: e.y, w: e.w, h: e.h - 84 }, g = G(-2000, 300), E = { ...G(0, 0), x: r.x, y: r.y, w: 1272, h: r.h }, D = { ...E, x: r.x + 1288 }, T = { ...E, w: r.w }
    igual([[], [g], [E], [D], [E, D], [T], [M.comTela(g, e, true)], [E, { ...D, x: D.x + 60 }]].map(l => M.cobre(l, r)), [false, false, false, false, true, true, true, false]) })
console.log("\n" + n + " testes passaram")
