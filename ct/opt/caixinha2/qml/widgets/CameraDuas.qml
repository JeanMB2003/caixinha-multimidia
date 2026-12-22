import QtQuick
// duas cameras; sem fundo, cada uma fica solta no papel de parede
Item { id: p; Cartaz {} readonly property bool empe: height > width; readonly property real m: w.semFundo ? 0 : 10
    Le { de: "alertas"; cada: 4000; running: w.vivo && !!w.cfg.destaca }
    function qual(k) { var id = k ? w.cfg.cam2 : w.cfg.cam1, c = cx.cameras.find(x => x.id === id); return c || cx.cameras[k] || null }
    Repeater { model: 2; CamQuadro { required property int index; readonly property var c: { cx.cameras; return p.qual(index) }
        width: p.empe ? p.width - 2 * p.m : (p.width - 2 * p.m - 10) / 2; height: p.empe ? (p.height - 2 * p.m - 10) / 2 : p.height - 2 * p.m; x: p.empe ? p.m : p.m + index * (width + 10); y: p.empe ? p.m + index * (height + 10) : p.m
        raio: Math.max(6, w.cfg.canto - (w.semFundo ? 0 : 8)); cam: c ? c.id : ""; modo: w.cfg.imagem || "vivo"; nome: !!w.cfg.mostraNome; destaca: !!w.cfg.destaca; onTocou: { raiz.camera = Math.max(0, cx.cameras.indexOf(c)); raiz.mostra("cameras", "cheia") } } } }
