import QtQuick
// a faixa com a pilula de quem ocupa o alto do monitor: app em tela cheia ou numa metade do LG. Fica escondida, por cima do app: ele nunca muda de tamanho por causa dela.
// Mouse em qualquer ponto do alto: a pilula acende no lugar dela. Parado ali um instante: a faixa desce. Mouse mais embaixo: ela sobe
Item { id: p; property int app: 0; property bool para: false; property string metade: ""      // para: algo por cima dele. metade: "" = tela cheia; cima ou baixo = so aquela metade
    readonly property Item chao: raiz.segundo ? raiz : null
    readonly property var parte: metade ? raiz.metade(metade, raiz.corte) : { x: 0, w: raiz.width }
    readonly property var casa: raiz.casa || raiz
    readonly property var g: casa.soltas[app] || null
    readonly property var jan: { casa.versao; return app ? casa.janelaDe(casa.identDe(app)) : null }
    // video ou F11 pedido pelo proprio app: fica sem ela, como a barra. Janela solta no alto, por cima: a vez e da pilula dela
    readonly property bool dele: !!jan && jan.cheio || (!!app && casa.identDe(app) === "video" && !!casa.videoVivo && casa.videoVivo.cheia)
    readonly property bool tampada: { var s = casa.soltas, x0 = (chao ? chao.dx : 0) + x, y = chao ? chao.dy : 0; for (var k in s) if (+k !== app && s[k].on && !raiz.atras[k] && s[k].y < y + 28 && s[k].y + s[k].h > y && s[k].x < x0 + width - 2 && s[k].x + s[k].w > x0 + 2) return true; return false }
    readonly property int u: app && !para && !dele && !tampada ? app : 0
    readonly property bool aberta: casa.menuJan.aberto && casa.menuJan.u === app && casa.menuJan.dono === p
    x: parte.x; width: parte.w; height: 28; clip: true; visible: u > 0 || ma.pressed || risco.y > -5
    property bool baixa: false; property bool peloMouse: false
    onUChanged: { if (ma.pressed) return; baixa = false; peloMouse = false; acende() }      // so a pilula, nunca a faixa: ela cobria o titulo do app
    onAbertaChanged: if (!aberta) acende()
    function acende() { risco.vista = u > 0; apaga.restart() }
    Timer { id: apaga; interval: 3500; onTriggered: risco.vista = false }
    readonly property bool noVao: ponteiro.visible && ponteiro.x >= x && ponteiro.x < x + width
    readonly property bool encostado: u > 0 && !casa.andando && !arrasto.ativo && noVao && ponteiro.y < 3
    readonly property bool emCima: noVao && ponteiro.y < 32
    // o mouse parado em cima da pilula abre o cartao, sem clicar
    readonly property bool sobre: u > 0 && risco.vista && !casa.andando && !arrasto.ativo && !ma.pressed && noVao && ponteiro.y < 28 && Math.abs(ponteiro.x - x - width / 2) < 50
    property bool ja: false; onSobreChanged: if (!sobre) ja = false
    Timer { interval: 260; running: p.sobre && !p.ja && !p.aberta; onTriggered: { p.ja = true; casa.menuJan.abreCheia(p); casa.menuJan.peloMouse = true } }
    onEncostadoChanged: if (encostado) acende()
    onEmCimaChanged: if (emCima && baixa) peloMouse = true
    Timer { interval: 350; running: p.encostado; onTriggered: { p.peloMouse = true; p.baixa = true } }
    Timer { interval: p.peloMouse ? 150 : 3500; running: p.baixa && !p.emCima && !p.aberta && !ma.pressed; onTriggered: p.baixa = false }
    Rectangle { width: parent.width; height: 28; y: (p.baixa || p.aberta) && p.u ? 0 : -28; color: raiz.painel; Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } }
    // entra e sai pela borda, sem apagar; com a faixa embaixo dele, vai junto para o meio dela
    Risco { id: risco; property bool vista: false; readonly property bool fica: !!p.u && (vista || p.baixa || p.aberta); anchors.horizontalCenter: parent.horizontalCenter; y: !fica ? -6 : p.baixa || p.aberta ? 12 : 8
        Behavior on y { NumberAnimation { duration: risco.fica ? 200 : 240; easing.type: Easing.BezierSpline; easing.bezierCurve: risco.fica ? [.2, 0, 0, 1, 1, 1] : [1, 0, .8, 1, 1, 1] } } }
    // o dedo na beirada, no meio. O clique do mouse ali segue para o app
    MouseArea { visible: !p.baixa; anchors.horizontalCenter: parent.horizontalCenter; width: 220; height: 8; preventStealing: true; onPressed: e => { if (e.source === Qt.MouseEventNotSynthesized) e.accepted = false; else { p.peloMouse = false; p.baixa = true } } }
    // tocar na pilula abre o cartao; arrastar por qualquer parte da faixa tira o app dali, ja como janela solta debaixo do ponteiro
    MouseArea { id: ma; property int w: 0; property point a; property real gx; property real gy; property bool mexeu: false; property bool fechou: false
        readonly property bool toda: p.baixa || p.aberta || pressed; enabled: toda || risco.vista; x: toda ? 0 : (p.width - width) / 2; y: toda ? 0 : 3; width: toda ? p.width : 100; height: toda ? 28 : 20
        preventStealing: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
        function menu(x) { casa.menuJan.abreCheia(p) }
        onPressed: e => { w = p.app; fechou = p.aberta && !casa.menuJan.peloMouse; mexeu = false; a = casa.ponto(ma, e.x, e.y, p.chao) }
        // sai do lugar ja como janela solta, debaixo do ponteiro. De uma metade, a outra se solta tambem (Tela.qml, soltaPar)
        function solta1() { mexeu = true; casa.menuJan.aberto = false; raiz.solta(w); var s = casa.soltas[w]; gx = Math.max(raiz.dx, Math.min(raiz.dx + raiz.width - s.w, a.x - s.w / 2)); gy = a.y - 14; casa.traz(w); casa.andando = w }
        onPositionChanged: e => { if (!(pressedButtons & Qt.LeftButton)) return; var q = casa.ponto(ma, e.x, e.y, p.chao)
            if (!mexeu) { if (Math.abs(q.x - a.x) < 10 && Math.abs(q.y - a.y) < 10) return; solta1() }
            casa.leva(w, gx + q.x - a.x, gy + q.y - a.y, a.x, q) }
        function fim() { if (casa.andando === w) casa.largou(w); p.baixa = false }
        onReleased: e => { if (mexeu) return fim(); var x = casa.ponto(ma, e.x, e.y, p.chao).x, m = (p.chao ? p.chao.dx : 0) + p.x + p.width / 2
            if (e.button === Qt.RightButton) return menu(x)
            if (Math.abs(x - m) < 110) { if (fechou) casa.menuJan.aberto = false; else menu(e.source === Qt.MouseEventNotSynthesized ? x : m) } else if (p.aberta) casa.menuJan.aberto = false }
        onCanceled: { casa.alvoEnc = null; if (mexeu) fim() }
        onDoubleClicked: e => { if (e.button !== Qt.LeftButton || Math.abs(e.x - width / 2) < 110) return; if (p.metade) raiz.poe(w, "cheia"); else raiz.solta(w) } } }
