import QtQuick
import QtWayland.Compositor
// a mesma superficie de um app (ou de um menu dele) no segundo monitor. Irmao do Superficie.qml: sem mandar no app, so mostra e passa o mouse
WaylandQuickItem {
    id: s; property Item chao: null
    output: chao ? chao.tela : null; transformOrigin: Item.TopLeft; scale: 1 / raiz.densidade; smooth: true
    touchEventsEnabled: true; focusOnClick: false
    function acerta() {
        if (!surface || surface.destinationSize.width <= 0) return
        var w = surface.destinationSize.width * raiz.densidade, h = surface.destinationSize.height * raiz.densidade
        if (width !== w) width = w
        if (Math.abs(height - h) > .5) height = h }   // o nativo.cpp mexe 0,02 para refazer o recorte
    onSurfaceChanged: acerta()
    onWidthChanged: acerta()
    onHeightChanged: acerta()
    onSurfaceDestroyed: bufferLocked = true
    Connections { target: s.surface; function onDestinationSizeChanged() { s.acerta() } }
}
