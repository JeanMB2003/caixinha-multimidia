import QtQuick
// a faixa e a pilula do alto da janela solta: arrastar move, tocar na pilula (ou o botao direito em qualquer parte) abre o MenuJanela, dois toques na faixa aumentam
MouseArea { id: ma; property int uid; property Item chao: null; property bool pilula: false
    property point a; property real gx; property real gy; property bool mexeu: false
    preventStealing: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
    function daqui(e) { return raiz.ponto(ma, e.x, e.y, chao) }
    // a area maior da pilula e do dedo. O mouse na beirada de cima muda o tamanho (BordasJanela), como no Windows
    onPressed: e => { if (pilula && e.source === Qt.MouseEventNotSynthesized && e.y < 22 && !raiz.soltas[uid].max) { e.accepted = false; return }
        var era = raiz.menuJan.aberto && raiz.menuJan.u === uid && !raiz.menuJan.peloMouse; raiz.traz(uid); mexeu = false; a = daqui(e); if (e.button === Qt.RightButton) return
        var g = raiz.soltas[uid]; gx = g.x; gy = g.y; fechou = era; if (!pilula) { raiz.menuJan.aberto = false; raiz.andando = uid } }
    property bool fechou: false      // tocar na pilula de novo so fecha
    onPositionChanged: e => { if (!(pressedButtons & Qt.LeftButton)) return; var q = daqui(e)
        if (!mexeu && Math.abs(q.x - a.x) < 10 && Math.abs(q.y - a.y) < 10) return
        mexeu = true; raiz.menuJan.aberto = false; raiz.andando = uid; if (raiz.flutU === uid) raiz.flutU = 0
        raiz.leva(uid, gx + q.x - a.x, gy + q.y - a.y, a.x, q) }
    onReleased: e => { if (e.button === Qt.RightButton) { raiz.menuJan.abre(uid, daqui(e).x, chao); return }
        if (raiz.andando === uid) raiz.largou(uid)
        if (mexeu || !pilula) return
        var g = raiz.soltas[uid]; if (fechou || !g) raiz.menuJan.aberto = false; else raiz.menuJan.abre(uid, e.source === Qt.MouseEventNotSynthesized ? daqui(e).x : g.x + g.w / 2, chao) }
    onCanceled: { raiz.alvoEnc = null; if (raiz.andando === uid) raiz.largou(uid) }
    onDoubleClicked: e => { if (!pilula && e.button === Qt.LeftButton) raiz.aumenta(uid) }
}
