import QtQuick
import QtWayland.Compositor
// superficie de um app em pixels reais (2 por ponto) e mostrada na metade: as camadas internas (listas, videos) usam essa mesma escala
ShellSurfaceItem {
    id: s
    output: raiz.tela; transformOrigin: Item.TopLeft; scale: 1 / raiz.densidade; smooth: true
    touchEventsEnabled: true; autoCreatePopupItems: false; moveItem: Item {}
    function acerta() {
        if (!surface || surface.destinationSize.width <= 0) return
        var w = surface.destinationSize.width * raiz.densidade, h = surface.destinationSize.height * raiz.densidade
        if (width !== w) width = w
        if (Math.abs(height - h) > .5) height = h }   // o nativo.cpp mexe 0,02 para refazer o recorte
    onWidthChanged: acerta()
    onHeightChanged: acerta()
    Connections { target: s.surface; function onDestinationSizeChanged() { s.acerta() } }
}
