import QtQuick
import "Vivo.js" as V
// o papel de parede em movimento. vidro 1 = fosco, para o fundo dos paineis e dos apps: mostra o pedaco do papel que esta atras dele
ShaderEffect { id: v
    property bool fosco: false; property color tinta: "transparent"; property bool para: false      // para: nao precisa andar agora. O app desenhado fora da vista (Janela.qml, -5000) mostra o pedaco do lugar para onde vai
    property Item folha: raiz      // o desenho inteiro que este papel cobre: a caixinha, ou o segundo monitor (Segunda.qml)
    readonly property var jeito: raiz.vivo || ({ t: 0 }); readonly property var bs: jeito.b || []
    readonly property bool anda: visible && !para && !!raiz.vivo; property bool conta: false
    onAndaChanged: soma(anda); Component.onCompleted: soma(anda); Component.onDestruction: soma(false)
    function soma(s) { if (s !== conta) { conta = s; raiz.vivoN += s ? 1 : -1 } }
    property real t: raiz.vivoT; Binding on t { when: !v.anda; value: v.t; restoreMode: Binding.RestoreBinding }      // parado de verdade: o outro monitor pode estar andando
    property real tipo: jeito.t; property real forca: 1; property real vidro: fosco ? 1 : 0; property real raio: 0
    property size tam: Qt.size(width, height)
    readonly property real prop1: grande.implicitHeight > 0 ? grande.implicitWidth / grande.implicitHeight : 1; readonly property real prop2: folha.width / folha.height
    property size corte: prop2 < prop1 ? Qt.size(prop2 / prop1, 1) : Qt.size(1, prop1 / prop2)
    property rect area: { if (!fosco) return Qt.rect(0, 0, 1, 1); t; var p = mapToItem(raiz, 0, 0), x = p.x < -2500 ? p.x + 5000 : p.x; return Qt.rect(x / raiz.width, p.y / raiz.height, width / raiz.width, height / raiz.height) }
    function q4(b) { return b ? Qt.vector4d(b[0], b[1], b[2], b[3]) : Qt.vector4d(0, 0, 0, 0) }
    property vector4d b1: q4(bs[0]); property vector4d b2: q4(bs[1]); property color veu: tinta
    property var grande: Image { source: raiz.vivoArq; sourceSize.height: v.fosco ? 64 : 1920; asynchronous: true }
    property var mini: Image { source: raiz.vivoArq; sourceSize: Qt.size(10, 10); asynchronous: true }
    readonly property bool pronto: grande.status === Image.Ready && mini.status === Image.Ready && status !== ShaderEffect.Error
    fragmentShader: Qt.resolvedUrl("vivo.qsb") }
