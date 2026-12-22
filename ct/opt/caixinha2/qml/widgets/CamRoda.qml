import QtQuick
import ".."
// camera em "Alternar": todas passam como num grupo, sem fim para os dois lados. Dedo, rodinha ou sozinha a cada tantos segundos.
// Dentro de um grupo, passa no sentido contrario ao dele (w.contra).
Item { id: p
    readonly property bool cima: w.contra ? w.contra === "cima" : w.cfg.camSentido === "cima"
    readonly property int n: cx.cameras.length
    readonly property int voltas: n > 1 ? 400 : 1
    readonly property int vez: n ? lv.currentIndex % n : 0
    readonly property var atual: cx.cameras[vez] || null
    property double pausa: 0
    property double ate: 0
    property int vistas: 0             // quantas ja passaram sozinhas nesta volta
    function passa(d) { if (n > 1) lv.currentIndex = Math.max(0, Math.min(lv.count - 1, lv.currentIndex + d)) }
    function mexeu() { pausa = Date.now() + 20000 }
    function roda(d) { mexeu(); if (!d || Date.now() < ate) return; ate = Date.now() + 280; passa(d < 0 ? 1 : -1) }
    signal abre(var cam)
    Recorte { anchors.fill: parent; raio: w.raio
        // clip: sem ele a camera vizinha, fora do widget, nao aparece mas recebe o toque
        ListView { id: lv; anchors.fill: parent; clip: true; orientation: p.cima ? ListView.Vertical : ListView.Horizontal; interactive: p.n > 1; cacheBuffer: 0
            snapMode: ListView.SnapOneItem; highlightRangeMode: ListView.StrictlyEnforceRange; highlightMoveDuration: 320; boundsBehavior: Flickable.StopAtBounds
            model: p.n * p.voltas; onMovementStarted: p.mexeu()
            onCountChanged: if (p.n > 1) { highlightMoveDuration = 0; currentIndex = p.n * p.voltas / 2; positionViewAtIndex(currentIndex, ListView.Beginning); Qt.callLater(() => highlightMoveDuration = 320) }
            delegate: CamQuadro { required property int index; width: lv.width; height: lv.height; raio: 0; contorno: false; cam: (cx.cameras[index % Math.max(1, p.n)] || { id: "" }).id; modo: w.cfg.imagem; nome: !!w.cfg.mostraNome && w.estilo !== "imagem"; etiqueta: w.estilo !== "imagem"; destaca: !!w.cfg.destaca
                onTocou: if (w.cfg.toque === "trocar") { p.mexeu(); p.passa(1) } else p.abre(p.atual) } }
        Contorno { raio: w.raio; visible: !!w.cfg.destaca && !!p.atual && !lv.moving && wd.alertas.some(a => a.agora && a.cam === p.atual.id) } }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton; onWheel: e => p.roda(e.angleDelta.y || e.angleDelta.x) }
    Timer { interval: Math.max(3, w.cfg.camAuto) * 1000; repeat: true; running: w.vivo && w.cfg.camAuto > 0 && p.n > 1; onTriggered: { if (Date.now() < p.pausa || lv.moving) return; if (++p.vistas >= p.n) { p.vistas = 0; if (w.fimDaVolta && w.fimDaVolta()) return } p.passa(1) } }
    Rectangle { visible: p.n > 1 && p.width > 150 && p.height > 90; color: "#C8140C12"; radius: 10; width: p.cima ? 19 : pn.width + 18; height: p.cima ? pn.height + 18 : 19
        // dentro de um grupo que passa de lado, as bolinhas dele ficam embaixo e estas na direita (ou o contrario)
        x: p.cima ? p.width - width - 10 : (p.width - width) / 2; y: p.cima ? (p.height - height) / 2 : p.height - height - 10
        Grid { id: pn; anchors.centerIn: parent; columns: p.cima ? 1 : 99; spacing: 6; Repeater { model: p.n; Rectangle { required property int index; readonly property bool on: p.vez === index; width: on && !p.cima ? 18 : 7; height: on && p.cima ? 18 : 7; radius: 4; color: on ? raiz.realce : "#C9B3BB" } } } } }
