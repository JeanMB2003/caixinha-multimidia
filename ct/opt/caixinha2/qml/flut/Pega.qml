import QtQuick
// arrasta a janela flutuante; um toque sem andar vale como toque
MouseArea { id: mp; preventStealing: true; property point p0; property point q0; property bool andou; signal tocou()
    onPressed: e => { p0 = mapToItem(raiz, e.x, e.y); q0 = Qt.point(fj.px, fj.py); andou = false }
    onPositionChanged: e => { var p = mapToItem(raiz, e.x, e.y); if (Math.abs(p.x - p0.x) + Math.abs(p.y - p0.y) > 8) andou = true; if (andou) { fj.px = q0.x + p.x - p0.x; fj.py = q0.y + p.y - p0.y } }
    onClicked: if (!andou) tocou()
    onReleased: if (andou) fj.prende() }
