import QtQuick
import QtQuick.Effects
// a imagem de um app dentro de um retangulo de cantos redondos: a largura inteira dele, cortando embaixo se nao couber.
// Serve com o app guardado tambem. "viva" acompanha o app em tempo real; sem ela fica o ultimo quadro
Item { id: im
    property var janela: null
    property bool viva: false
    property real raio: 18
    readonly property Item miolo: janela ? janela.miolo : null
    readonly property real mw: miolo ? miolo.width : 1
    onMioloChanged: if (miolo) ses.scheduleUpdate()
    // guarda o app inteiro na proporcao dele; quem corta e a mascara, entao mudar de tamanho nunca estica
    readonly property real alto: miolo && mw > 0 ? width * miolo.height / mw : height
    ShaderEffectSource { id: ses; width: im.width; height: im.alto; visible: false; live: im.viva; smooth: true; mipmap: true; sourceItem: im.miolo
        textureSize: { var l = im.pequena ? Math.round(im.width * 2) : 1080; return Qt.size(l, Math.max(2, Math.round(l * (im.miolo ? im.miolo.height : 1) / im.mw))) } }
    property bool pequena: false
    // tela da propria caixinha so tem imagem enquanto alguem olha (ver olhos em Janela.qml)
    property bool acorda: false
    readonly property var quem: acorda && janela && janela.interno ? janela : null
    property var olhando: null
    function olha(n) { if (olhando === n) return; if (olhando) olhando.olhos--; olhando = n; if (n) n.olhos++ }
    onQuemChanged: olha(quem)
    Component.onDestruction: olha(null)
    Item { id: mk; width: im.width; height: im.alto; visible: false; layer.enabled: true; layer.smooth: true; Rectangle { width: im.width; height: Math.min(im.height, im.alto); radius: Math.min(im.raio, height / 2, width / 2) } }
    MultiEffect { width: im.width; height: im.alto; source: ses; autoPaddingEnabled: false; maskEnabled: true; maskThresholdMin: .5; maskSpreadAtMin: 1; maskSource: mk; visible: !!im.miolo }
}
