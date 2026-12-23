import QtQuick
import QtWayland.Compositor
// menus e dicas que a janela "dono" abre por cima dela
Item { id: md; property var dono: null
    property rect limite: { var p = md.width, o = md.mapToItem(raiz, 0, 0); return Qt.rect(-o.x, -o.y, raiz.width, raiz.height) }
    Repeater { model: raiz.menusApps
        Item { id: mp; required property int uid; property var x0: raiz.pops[uid]; property bool meu: !!x0 && !!md.dono && raiz.popRaiz(x0) === md.dono
            property var pos: meu ? raiz.popPos(x0, md.limite) : ({ x: 0, y: 0 }); property rect g: x0 ? x0.s.windowGeometry : Qt.rect(0, 0, 0, 0)
            visible: meu; x: pos.x - g.x; y: pos.y - g.y
            Superficie { focusOnClick: false; Component.onCompleted: if (mp.meu) shellSurface = mp.x0.s
                onSurfaceDestroyed: raiz.popSome(mp.uid) } } } }
