import QtQuick
import "Catalogo.js" as Cat
// varios aparelhos: em quadradinhos ou em lista, soltos no papel de parede ou dentro de um cartao so
Item { id: p; readonly property var ids: w.cfg.aparelhos.length ? w.cfg.aparelhos : [""]
    readonly property int n: ids.length
    readonly property bool cartao: w.cfg.cartao && !w.nu
    readonly property real m: cartao ? 12 : 0
    readonly property real vao: cartao || w.nu ? 8 : 12
    readonly property int cols: w.cfg.jeito === "lista" ? (width > height * 1.6 ? n : 1) : Cat.colunasDe(n, width - 2 * m, height - 2 * m, vao)
    readonly property int lins: Math.ceil(n / cols)
    readonly property real lw: (width - 2 * m - (cols - 1) * vao) / cols
    readonly property real lh: (height - 2 * m - (lins - 1) * vao) / lins
    Cartaz { visible: p.cartao }
    Repeater { model: p.n; Aparelho { required property int index; readonly property int k: Math.floor(index / p.cols); readonly property int sobra: k === p.lins - 1 ? p.n - k * p.cols : p.cols
        eid: p.ids[index] || ""; raio: p.cartao ? Math.max(8, w.cfg.canto - 8) : w.cfg.canto; apagado: p.cartao || w.nu ? w.leve : w.corFundo; aceso: p.cartao || w.nu ? w.ac : w.aceso; border.width: on || p.cartao || w.nu ? 0 : w.comContorno; border.color: w.contorno
        // a ultima fileira, se faltar gente, ocupa a largura toda
        width: sobra === p.cols ? p.lw : (p.width - 2 * p.m - (sobra - 1) * p.vao) / sobra; height: p.lh; x: p.m + (index - k * p.cols) * (width + p.vao); y: p.m + k * (p.lh + p.vao) } } }
