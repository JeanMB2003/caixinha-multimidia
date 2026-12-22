.pragma library
// encaixa quadros de tamanhos diferentes numa grade, na ordem da lista. lins = 0: uma pagina so, cresce para baixo
function arruma(itens, cols, lins) {
    var pos = {}, pag = 0, oc = {}, usadas = 0
    function cabe(c, l, w, h) { if (c + w > cols || lins && l + h > lins) return false; for (var y = l; y < l + h; y++) for (var x = c; x < c + w; x++) if (oc[y + ":" + x]) return false; return true }
    for (var it of itens) {
        var w = Math.max(1, Math.min(cols, it.w || 1)), h = Math.max(1, lins ? Math.min(lins, it.h || 1) : it.h || 1), achou = null
        while (!achou) {
            for (var l = 0; l < (lins || 999) && !achou; l++) for (var c = 0; c < cols; c++) if (cabe(c, l, w, h)) { achou = [c, l]; break }
            if (!achou) { pag++; oc = {} } }
        for (var y = achou[1]; y < achou[1] + h; y++) for (var x = achou[0]; x < achou[0] + w; x++) oc[y + ":" + x] = 1
        usadas = Math.max(usadas, achou[1] + h); pos[it.id] = { p: pag, c: achou[0], l: achou[1], w: w, h: h } }
    return { pos: pos, paginas: pag + 1, lins: usadas } }
