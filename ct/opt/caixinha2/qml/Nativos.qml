import QtQuick
// janelas dos widgets do Linux. O plasmawindowed e um processo so: abre um de cada vez, e a janela que chega e do primeiro da fila
QtObject {
    id: n
    property int rev: 0
    property var janelas: ({})     // chave do widget -> { t: toplevel, s: xdgSurface }
    property var estados: ({})     // abrindo | aberto | falhou
    property var fila: []
    property bool abrindo: false
    function poe(k, e) { if (e) estados[k] = e; else delete estados[k]; rev++ }
    function pede(k, plugin) {
        if (janelas[k] || fila.some(f => f.k === k)) return
        fila.push({ k: k, p: plugin }); poe(k, "abrindo"); anda() }
    function anda() {
        if (abrindo || !fila.length) return
        if (!wd.abreNativo(fila[0].p)) { poe(fila.shift().k, "falhou"); return anda() }
        abrindo = true; prazo.restart() }
    function espera(id) { return /plasmawindowed/i.test(id) && abrindo }
    function recebe(t, s) {
        prazo.stop(); abrindo = false
        var k = fila.shift().k
        if (k === "") { t.sendClose(); return anda() }        // foi removido enquanto abria
        janelas[k] = { t: t, s: s }; poe(k, "aberto")
        s.surface.surfaceDestroyed.connect(() => { if (janelas[k] && janelas[k].s === s) { delete janelas[k]; poe(k, "falhou") } })
        anda() }
    function fecha(k) {
        fila.forEach((f, i) => { if (f.k === k) { if (i === 0 && abrindo) f.k = ""; else fila.splice(i, 1) } })
        var j = janelas[k]; if (j) { delete janelas[k]; j.t.sendClose() } poe(k, "") }
    property Timer prazo: Timer { interval: 20000; onTriggered: { n.abrindo = false; var f = n.fila.shift(); if (f && f.k) n.poe(f.k, "falhou"); n.anda() } }
}
