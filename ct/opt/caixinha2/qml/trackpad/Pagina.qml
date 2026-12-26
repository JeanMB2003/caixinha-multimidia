import QtQuick
import ".."
import "gestos.js" as G
// app Trackpad: o dedo aqui vira o mouse do PC (partes/trackpad.py), a mesma setinha, que atravessa para o segundo monitor
Item { id: a; property bool noFloat: false
    readonly property int uid: { raiz.versao; return raiz.uidDe("trackpad") }
    readonly property bool solto: raiz.ehSolta(uid)
    readonly property bool cheio: raiz.a === uid && !raiz.dividida
    readonly property real vel: mexida >= 0 ? mexida : aj.v.trackpad_vel === undefined ? .5 : aj.v.trackpad_vel
    property real mexida: -1      // enquanto o dedo esta na barrinha
    Timer { id: guarda; interval: 400; onTriggered: { aj.muda("trackpad_vel", a.mexida); a.mexida = -1 } }
    onVisibleChanged: if (visible) tkp.abre(); else { deslize.running = false; area.fim(); tkp.larga() }
    Component.onCompleted: if (visible) tkp.abre()
    Connections { target: raiz
        function onSegundaChanged() { if (!raiz.segunda && a.visible) tkp.anda(0, 0) }      // o monitor saiu com a setinha nele: ela volta para ca
        function onTecladoChanged() { a.cede() } }
    // o teclado sobe por baixo da janela solta, e depois ela volta para onde estava
    property var era: null
    function cede() { if (!solto) { era = null; return } var g = raiz.soltas[uid]
        if (raiz.teclado && visible) { var l = tecladoItem.lugar - 8; if (g.y + g.h <= l) return
            var h = Math.min(g.h, l - 8); era = { y: g.y, h: g.h, yy: l - h }; raiz.viraJanela(uid); raiz.mexeSolta(uid, { y: l - h, h: h }) }
        else if (era) { if (Math.abs(g.y - era.yy) < 3) { raiz.viraJanela(uid); raiz.mexeSolta(uid, { y: era.y, h: era.h }) } era = null } }
    function faz(l) { for (var x of l) if (x[0] === "m") tkp.anda(x[1], x[2]); else if (x[0] === "b") tkp.botao(x[1], !!x[2]); else if (x[0] === "r") tkp.rola(x[1], x[2]); else { deslize.vx = x[1]; deslize.vy = x[2]; deslize.running = true } }
    // soltou rolando: continua um pouco e para, como no touchpad
    FrameAnimation { id: deslize; running: false; property real vx; property real vy
        onTriggered: { var ms = Math.min(50, frameTime * 1000); tkp.rola(vx * ms, vy * ms); var q = Math.exp(-ms / 325); vx *= q; vy *= q; if (Math.hypot(vx, vy) < .03) running = false } }
    // nada do que cair aqui passa para quem esta atras
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onWheel: {} }
    readonly property real alto: cheio ? Math.min(height, raiz.teclado ? tecladoItem.lugar - 8 : height - 18) : height
    readonly property bool baixo: alto < 300      // com o teclado aberto na horizontal: o toque faz o papel dos botoes
    Item { x: 14; y: a.solto || a.noFloat ? 4 : 14; width: a.width - 28; height: a.alto - y - 14
        Row { id: topo; width: parent.width; height: 48; spacing: 14
            Redondo { id: kb; icone: "keyboard"; destaque: raiz.teclado; onTocou: raiz.teclado = !raiz.teclado }
            Icone { id: im; text: "mouse"; opacity: .8; anchors.verticalCenter: parent.verticalCenter }
            Item { height: 48; width: topo.width - kb.width - im.width - 78 - 3 * topo.spacing
                Deslizante { x: 10; width: parent.width - 20; anchors.verticalCenter: parent.verticalCenter; valor: a.vel; onMudou: v => { a.mexida = v; guarda.restart() } } }
            Txt { width: 78; text: a.vel < .34 ? "Devagar" : a.vel > .66 ? "Rápido" : "Normal"; tam: 15; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter } }
        Rectangle { id: pad; objectName: "trackpad"; y: 58; width: parent.width; height: parent.height - y - (a.baixo ? 0 : 82); radius: 22; color: Qt.rgba(1, 1, 1, area.g.n > 0 ? .11 : .08); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
            Column { visible: pad.height > 130; anchors.centerIn: parent; width: parent.width - 30; spacing: 6; opacity: .55
                Repeater { model: ["Um dedo move, toque clica", "Dois dedos rolam, toque com dois é o botão direito", "Toque duas vezes e segure para arrastar"]
                    Txt { required property string modelData; text: modelData; width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 15; wrapMode: Text.Wrap } } }
            MultiPointTouchArea { id: area; anchors.fill: parent; mouseEnabled: false; maximumTouchPoints: 5
                property var g: G.novo()
                function l(p) { return p.map(q => ({ id: q.pointId, x: q.x, y: q.y })) }
                function fim() { a.faz(G.larga(g)); espera.stop(); gChanged() }
                Timer { id: espera; interval: G.SEGURA; onTriggered: a.faz(G.segura(area.g)) }
                onPressed: p => { deslize.running = false; G.toca(g, l(p), Date.now()); if (g.segue) espera.restart(); else espera.stop(); gChanged() }
                onUpdated: p => a.faz(G.anda(g, l(p), Date.now(), a.vel))
                onReleased: p => { a.faz(G.solta(g, l(p), Date.now())); if (!g.n) espera.stop(); gChanged() }
                onCanceled: fim() } }
        Row { visible: !a.baixo; anchors.bottom: parent.bottom; width: parent.width; height: 72; spacing: 10
            Repeater { model: [["Esquerdo", G.ESQ], ["Direito", G.DIR]]
                Rectangle { id: bt; required property var modelData; objectName: "trackpad" + modelData[0]; width: (parent.width - 10) / 2; height: 72; radius: 18; property bool on: false; color: Qt.rgba(1, 1, 1, on ? .27 : .11)
                    function poe(v) { if (v === on) return; on = v; tkp.botao(modelData[1], v) }
                    onVisibleChanged: if (!visible) poe(false)
                    Txt { anchors.centerIn: parent; text: bt.modelData[0]; font.weight: Font.DemiBold }
                    MultiPointTouchArea { anchors.fill: parent; mouseEnabled: false; maximumTouchPoints: 1; onPressed: bt.poe(true); onReleased: bt.poe(false); onCanceled: bt.poe(false) } } } } } }
