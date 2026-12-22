import QtQuick
import ".."
import "../widgets/Catalogo.js" as Cat
// contorno do widget escolhido, com alcas nos quatro lados. O tamanho e livre; a grade so conta as casas
Item {
    id: a
    readonly property string uid: ini.sel
    readonly property var alvo: { uid; ini.model.count; return uid ? ini.itemDe(uid) : null }
    property bool mexendo: false
    property real rx; property real ry; property real rw; property real rh
    visible: !!alvo && ini.editando && ini.levado === "" && !alvo.fixo
    x: alvo ? alvo.x - 7 : 0; y: alvo ? alvo.y - 7 : 0; width: alvo ? alvo.width + 14 : 0; height: alvo ? alvo.height + 14 : 0
    // a linha segue os cantos do proprio widget
    Rectangle { anchors.fill: parent; anchors.margins: 1; color: "transparent"; radius: a.alvo ? a.alvo.canto + 6 : 30; border.width: 2; border.color: "white" }
    // grupo "juntos": arrastar a divisa da mais espaco para um ou para o outro
    readonly property var cfg: alvo && alvo.tipo === "grupo" ? Cat.completa("grupo", JSON.parse(alvo.cfgt)) : null
    readonly property var ms: cfg && cfg.estilo === "juntos" ? cfg.membros : []
    Divisas { anchors.fill: parent; anchors.margins: 7; z: 2; cfg: a.cfg; ms: a.mexendo ? [] : a.ms; pesos: a.alvo ? a.alvo.pesos : null
        onArrasta: l => a.alvo.pesos = l; onCancela: a.alvo.pesos = null; onPronto: m => { var it = a.alvo; ini.mudaCfg(a.uid, "membros", m); it.pesos = null } }
    Rectangle { visible: a.mexendo; anchors.centerIn: parent; width: 130; height: 42; radius: 21; color: "white"; Txt { anchors.centerIn: parent; color: "#4A1026"; tam: 18; font.weight: Font.Bold; text: ini.casasW(a.rw) + " × " + ini.casasH(a.rh) } }
    Repeater { model: 4      // 0 esquerda, 1 direita, 2 cima, 3 baixo
        Item { id: al; required property int index; readonly property bool hor: index < 2; width: 48; height: 48
            x: hor ? (index ? a.width - 24 : -24) : a.width / 2 - 24; y: hor ? a.height / 2 - 24 : (index === 3 ? a.height - 24 : -24)
            Rectangle { anchors.centerIn: parent; width: al.hor ? 10 : 42; height: al.hor ? 42 : 10; radius: 5; color: "white"; border.width: 1; border.color: "#30000000"; scale: .8 }
            MouseArea { anchors.fill: parent; preventStealing: true; property point p0; property var r0
                onPressed: e => { p0 = mapToItem(raiz, e.x, e.y); var t = a.alvo; r0 = [t.x, t.y, t.width, t.height]; a.rx = t.x; a.ry = t.y; a.rw = t.width; a.rh = t.height; a.mexendo = true }
                onPositionChanged: e => { var p = mapToItem(raiz, e.x, e.y), dx = p.x - p0.x, dy = p.y - p0.y, k = al.index, e0 = Cat.estilo(a.alvo.tipo, JSON.parse(a.alvo.cfgt).estilo)
                    var li = Cat.limite(e0[2], Cat.completa(a.alvo.tipo, JSON.parse(a.alvo.cfgt))), mw = Math.max(76, li[0] * .8), mh = Math.max(66, li[1] * .8), x1 = a.alvo.pag * ini.width + ini.mx + 8, x2 = x1 + ini.cols * ini.pw - 16, y1 = ini.my + 6, y2 = y1 + ini.lins * ini.ph - 12
                    if (k === 1) a.rw = Math.max(mw, Math.min(x2 - r0[0], li[2], r0[2] + dx)); if (k === 3) a.rh = Math.max(mh, Math.min(y2 - r0[1], li[3], r0[3] + dy))
                    if (k === 0) { var nx = Math.max(x1, r0[0] + r0[2] - li[2], Math.min(r0[0] + r0[2] - mw, r0[0] + dx)); a.rw = r0[0] + r0[2] - nx; a.rx = nx } if (k === 2) { var ny = Math.max(y1, r0[1] + r0[3] - li[3], Math.min(r0[1] + r0[3] - mh, r0[1] + dy)); a.rh = r0[1] + r0[3] - ny; a.ry = ny } }
                onReleased: a.pronto()
                onCanceled: a.mexendo = false } } }
    Selo { visible: !a.mexendo; x: -10; y: -10; icone: "remove"; fundo: "white"; tinta: "#7A1230"; onTocou: ini.remove(a.uid) }
    Selo { visible: !a.mexendo; x: a.width - 22; y: -10; icone: "push_pin"; fundo: "#D0200C16"; tinta: "white"; onTocou: ini.poe(a.uid, { fixo: true }) }
    Selo { visible: !a.mexendo; x: a.width - 22; y: a.height - 22; icone: "tune"; fundo: raiz.realce; tinta: raiz.sobreRealce; onTocou: pers.abre(a.uid) }
    function pronto() {
        var t = alvo, cw = ini.casasW(rw), ch = ini.casasH(rh)
        var c = Math.max(0, Math.min(ini.cols - cw, Math.round((rx - t.pag * ini.width - ini.mx - (cw * ini.pw - rw) / 2) / ini.pw))), l = Math.max(0, Math.min(ini.lins - ch, Math.round((ry - ini.my - (ch * ini.ph - rh) / 2) / ini.ph)))
        if (t.livre) { ini.poe(uid, { lw: Math.round(rw), lh: Math.round(rh), col: c, lin: l, dx: Math.round(rx - t.pag * ini.width - ini.mx - c * ini.pw - (cw * ini.pw - Math.round(rw)) / 2), dy: Math.round(ry - ini.my - l * ini.ph - (ch * ini.ph - Math.round(rh)) / 2) }); mexendo = false; return }
        var m = ini.encaixe(uid, t.pag, c, l, cw, ch, true)
        if (m) { m.muda.forEach(x => ini.poe(x.uid, { col: x.col, lin: x.lin })); ini.poe(uid, { lw: Math.round(rw), lh: Math.round(rh), col: c, lin: l }) } else cx.aviso("Não cabe: tem widget fixo do lado ou a página está cheia")
        mexendo = false }
}
