import QtQuick
Item { id: p
    property int k: 0
    readonly property bool troca: w.cfg.camera === "*"
    readonly property var fixa: cx.cameras.find(c => c.id === w.cfg.camera)
    readonly property var atual: fixa && !k ? fixa : cx.cameras.length ? cx.cameras[((fixa ? cx.cameras.indexOf(fixa) : 0) + k) % cx.cameras.length] : null
    readonly property var roda: troca && ld.item ? d => ld.item.roda(d) : null      // o grupo em volta entrega a rodinha para ca
    readonly property bool gira: troca && w.cfg.camAuto > 0 && cx.cameras.length > 1
    function naFrente() { return null }
    function vaiPara(tipo) {}
    function abre(c) { raiz.camera = Math.max(0, cx.cameras.indexOf(c)); raiz.mostra("cameras", "cheia") }
    Le { de: "alertas"; cada: 4000; running: w.vivo && !!w.cfg.destaca }
    Loader { id: ld; anchors.fill: parent; active: p.troca; sourceComponent: CamRoda { onAbre: c => p.abre(c) } }
    CamQuadro { anchors.fill: parent; visible: !p.troca; raio: w.raio; cam: p.atual && !p.troca ? p.atual.id : ""; modo: p.troca ? "foto" : w.cfg.imagem; nome: !!w.cfg.mostraNome && w.estilo !== "imagem"; etiqueta: w.estilo !== "imagem"; destaca: !!w.cfg.destaca
        onTocou: if (w.cfg.toque === "trocar") p.k++; else p.abre(p.atual) } }
