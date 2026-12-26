import QtQuick
import QtQuick.Effects
// a imagem de um app dentro de um retangulo de cantos redondos: a largura inteira dele, cortando embaixo se nao couber.
// Serve com o app guardado tambem. "viva" acompanha o app em tempo real; sem ela fica o ultimo quadro
Item { id: im
    property var janela: null
    property bool viva: false
    property real raio: 18
    // um monitor nao desenha direto o que e do outro: quando o app mora la e a peca esta aqui (ou o contrario), vai uma foto, refeita enquanto "viva"
    readonly property Item ca: janela ? janela.mioloEm(raiz) : null
    readonly property Item miolo: ca || (janela ? janela.mioloMora : null)
    readonly property bool mesmo: !!ca
    function tira() { if (!mesmo && miolo && im.visible && miolo.width > 0 && miolo.height > 0) miolo.grabToImage(r => { foto.source = r.url }, Qt.size(840, Math.round(840 * miolo.height / miolo.width))) }
    Timer { interval: 400; repeat: true; triggeredOnStart: true; running: !im.mesmo && !!im.miolo && im.visible && im.viva; onTriggered: im.tira() }
    readonly property real mw: miolo ? miolo.width : 1
    onMioloChanged: if (miolo) ses.scheduleUpdate()
    // guarda o app inteiro na proporcao dele; quem corta e a mascara, entao mudar de tamanho nunca estica
    property bool enche: false      // cobre o retangulo inteiro, cortando dos lados se precisar (folha que cresce em tela deitada)
    readonly property real larg: enche && miolo && miolo.height > 0 ? Math.max(width, height * mw / miolo.height) : width
    readonly property real sobra: (larg - width) / 2
    readonly property real alto: miolo && mw > 0 ? larg * miolo.height / mw : height
    ShaderEffectSource { id: ses; width: im.larg; height: im.alto; visible: false; live: im.viva; smooth: true; mipmap: true; sourceItem: im.mesmo ? im.miolo : null
        textureSize: { var l = im.pequena ? Math.round(im.width * 2) : Math.max(1080, Math.round(im.mw * 1.5)); return Qt.size(l, Math.max(2, Math.round(l * (im.miolo ? im.miolo.height : 1) / im.mw))) } }
    Item { id: folha; width: im.larg; height: im.alto; visible: false; layer.enabled: !im.mesmo; layer.smooth: true; Image { id: foto; anchors.fill: parent; smooth: true; mipmap: true } }
    property bool pequena: false
    // tela da propria caixinha so tem imagem enquanto alguem olha (ver olhos em Janela.qml)
    property bool acorda: false
    readonly property var quem: acorda && janela && (janela.interno || !mesmo) ? janela : null
    property var olhando: null
    function olha(n) { if (olhando === n) return; if (olhando) olhando.olhos--; olhando = n; if (n) n.olhos++ }
    onQuemChanged: olha(quem)
    Component.onDestruction: olha(null)
    Item { id: mk; width: im.larg; height: im.alto; visible: false; layer.enabled: true; layer.smooth: true; Rectangle { x: im.sobra; width: im.width; height: Math.min(im.height, im.alto); radius: Math.min(im.raio, height / 2, width / 2) } }
    MultiEffect { x: -im.sobra; width: im.larg; height: im.alto; source: im.mesmo ? ses : folha; autoPaddingEnabled: false; maskEnabled: true; maskThresholdMin: .5; maskSpreadAtMin: 1; maskSource: mk; visible: !!im.miolo }
}
