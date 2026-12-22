import QtQuick
// medir fluidez, filmar quadro a quadro e comandos do soquete local (partes/controle.py)
Item {
    QtObject { id: medidor; property var q: []; property real ult: 0; property bool so: false   // so: conta apenas enquanto a pagina anda ou algo e arrastado
        function quadro() { if (inicioItem.vista && !inicioItem.listaPg.moving && !inicioItem.levado && so) { ult = 0; return } var t = Date.now(); if (t - ult < 100) q.push(t - ult); ult = t; if (q.length > 3000) q = q.slice(1500) }
        function conta() { if (!q.length) return "parado"; var s = 0, p = 0, r = 0; for (var x of q) { s += x; p = Math.max(p, x); if (x > 25) r++ } var n = q.length; q = []; return n + " quadros, media " + Math.round(1000 * n / s) + " fps, pior " + p + " ms, acima de 25 ms: " + r } }
    // "perfil nome": anota a hora de cada quadro durante 1,2 s e escreve no registro (nome, quadros, pior espera, esperas acima de 25 ms e quando)
    QtObject { id: perfil; property string nome; property var q: []; property double t0: 0
        function comeca(n) { nome = n; q = []; t0 = Date.now(); acaba.restart(); win.update() }
        function quadro() { if (nome) { q.push(Date.now() - t0); win.update() } } }   // pede o proximo quadro sempre: intervalo grande vira engasgo de verdade, nao tela parada
    Timer { id: acaba; interval: 1200; onTriggered: { var l = perfil.q, r = [], p = 0; for (var i = 0; i < l.length; i++) { var d = l[i] - (i ? l[i - 1] : 0); p = Math.max(p, d); if (d > 25) r.push(d + "@" + l[i]) } console.log("PERFIL", perfil.nome, l.length, "quadros, pior", p, "| lentos:", r.join(" ")); perfil.nome = "" } }
    QtObject { id: filme
        // quadro a quadro: a imagem do app esta na proporcao em que ele desenhou? sobra vazio na janela?
        function confere() { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (!w || !w.sup || !w.visible || !w.sup.surface) continue; var q = w.sup.surface, d = q.destinationSize, g = q.sourceGeometry
            var torto = g.height > 0 && d.height > 0 ? Math.abs(g.width / g.height / (d.width / d.height) - 1) : 0, sobra = w.veu ? 0 : w.height - d.height
            if (torto > .01 || sobra > 2) console.log("Q", n, w.ident, "torto", torto.toFixed(3), "sobra", Math.round(sobra), "janela", Math.round(w.height), "app", d.height, "imagem", q.bufferSize, g) } }
        property string pasta; property int falta: 0; property int n: 0
        function quadro() { if (falta <= 0) return; falta--; var k = ++n; raiz.grabToImage(r => r.saveToFile(pasta + "/f" + ("0" + k).slice(-2) + ".jpg"), Qt.size(raiz.width / 2, raiz.height / 2)) } }
    Connections { target: win; function onFrameSwapped() { medidor.quadro(); perfil.quadro(); filme.quadro(); if (filme.falta > 0) filme.confere() } }
    Connections { target: cx
        function onComando(c, a) {
            if (c === "foto") { raiz.grabToImage(r => cx.responde(r.saveToFile(a) ? "ok" : "falhou"), Qt.size(raiz.width * 1.5, raiz.height * 1.5)); return }
            if (c === "filme") { filme.pasta = a.split(" ")[0]; filme.falta = +a.split(" ")[1] || 20; filme.n = 0; return }   // guarda os proximos quadros (ver animacoes)
            if (c === "descanso") { if (a === "escuro") descansa.escurece(); else if (descansa.aberto) descansa.toca(); else descansa.abre(); return }
            if (c === "poe") { var h = a.split(" "); raiz.poe(lista.get(raiz.acha(h[0])).uid, h[1]); return }
            if (c === "mexe") { raiz.mexeCorte = a === "1"; return }
            if (c === "tecla") { raiz.especial(Qt.Key_Return); return }
            if (c === "medidas") { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w.sup) { console.log("M", w.ident, "janela", w.height, "item", w.sup.x, w.sup.y, w.sup.width, w.sup.height, "origem", w.sup.surface.sourceGeometry, w.sup.surface.destinationSize, w.sup.surface.bufferSize, w.sup.surface.bufferScale); for (var k of w.sup.children) console.log("  f", k, k.x, k.y, k.width, k.height, k.scale, k.output, k.surface ? k.surface.destinationSize : "", k.surface ? k.surface.bufferSize : "", k.surface ? k.surface.bufferScale : "") } } return }
            if (c === "vai") { raiz.central = true; centralItem.vai(a); return }
            if (c === "relogio") { raiz.relogioAba = +a; return }
            if (c === "perfil") { perfil.comeca(a); return }
            if (c === "fps") { medidor.so = a === "mexendo"; cx.responde(medidor.conta()); return }
            if (c === "abre") { var p = a.split(" "); raiz.abre(p[0], p[1] || "cheia", 0, 0) } else if (c === "gaveta") raiz.gaveta = !raiz.gaveta; else if (c === "central") raiz.central = !raiz.central
            else if (c === "barra") raiz.docaSubiu = !raiz.docaSubiu; else if (c === "inicio") raiz.vaiInicio(); else if (c === "teclado") raiz.teclado = !raiz.teclado; else if (c === "corte") raiz.corte = +a; 
            else if (c === "menu") menu.visible = true; else if (c === "fecha") { var k = raiz.acha(a); if (k >= 0) raiz.fecha(lista.get(k).uid) } else if (c === "digita") for (var z of a) raiz.tecla(z) } }
}
