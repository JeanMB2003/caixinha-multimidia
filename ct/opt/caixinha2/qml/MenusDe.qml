import QtQuick
import QtWayland.Compositor
// menus e dicas que a janela "dono" abre por cima dela
Item { id: md; property var dono: null
    Repeater { model: raiz.menusApps
        Item { id: mp; required property int uid; property var x0: raiz.pops[uid]; property bool meu: !!x0 && !!md.dono && raiz.popRaiz(x0) === md.dono
            property point pos: meu ? raiz.popPos(x0) : Qt.point(0, 0); property rect g: x0 ? x0.s.windowGeometry : Qt.rect(0, 0, 0, 0)
            visible: meu; x: pos.x - g.x; y: pos.y - g.y
            Superficie { Component.onCompleted: if (mp.meu) shellSurface = mp.x0.s
                onSurfaceDestroyed: raiz.popSome(mp.uid) } } } }
