import QtQuick
// o que muda no botao que esta embaixo do mouse (quem acha o botao e passa.cpp): uma luz leve que entra e sai.
// Icone de app cresce um pouco em vez disso (propriedade "sob" do ToqueApp).
Item { id: ps
    property Item alvo: raiz.sobMouse
    property Item antes: null
    property int vez: 0
    component Luz: Rectangle { id: lz; property bool liga: false; visible: opacity > 0; opacity: liga ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } }
        onVisibleChanged: if (!visible && !liga) parent = ps
        function em(m) {
            var b = m.parent && m.parent.bolaLuz
            if (b) { parent = b; x = 0; y = 0; width = b.width; height = b.height; radius = b.height / 2; color = b.color && b.color.a > .5 && b.color.hslLightness > .6 ? Qt.rgba(0, 0, 0, .08) : Qt.rgba(1, 1, 1, .08); liga = true; return }
            var p = m.parent, igual = p && p.radius !== undefined && Math.abs(p.width - m.width) <= 22 && Math.abs(p.height - m.height) <= 22, f = p && p.folgaPassa || 0
            parent = m; x = igual ? -m.x : -f; y = igual ? -m.y : 0; width = igual ? p.width : m.width + 2 * f; height = igual ? p.height : m.height
            radius = igual ? p.radius : Math.min(14, height / 2)
            color = igual && p.color && p.color.a > .5 && p.color.hslLightness > .6 ? Qt.rgba(0, 0, 0, .08) : Qt.rgba(1, 1, 1, .07)
            liga = true
        } }
    Luz { id: la } Luz { id: lb }
    onAlvoChanged: {
        la.liga = false; lb.liga = false
        if (antes && antes.sob !== undefined) antes.sob = false
        antes = alvo; if (!alvo) return
        if (alvo.sob !== undefined) { alvo.sob = true; return }
        vez = 1 - vez; (vez ? la : lb).em(alvo)
    }
}
