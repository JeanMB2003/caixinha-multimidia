import QtQuick
import ".."
// as fotos passando sozinhas: cada uma se aproxima devagar enquanto a outra aparece por cima. Tocar sai
Rectangle { id: s; property var lista: []; property int n: 0; property bool um: true; property bool aberto: false; color: "black"; visible: opacity > 0; opacity: aberto ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 350 } }
    function abre(l, p) { lista = l; n = Math.max(0, l.findIndex(f => f.p === p)); um = true; a1.poe(l[n].p); b1.poe(""); aberto = true }
    function passa() { n = (n + 1) % lista.length; (um ? b1 : a1).poe(lista[n].p); espera.restart() }
    component Lado: Item { id: i; property bool vez; property real k: 0; property int jeito: 0; anchors.fill: parent; z: vez ? 1 : 0; opacity: vez ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 1400; easing.type: Easing.InOutSine } }
        function poe(p) { jeito = Math.floor(Math.random() * 4); im.source = p ? arq.url(p) : ""; anda.restart() }
        readonly property alias pronta: im.status
        Image { id: fu; anchors.fill: parent; source: im.source; fillMode: Image.PreserveAspectCrop; asynchronous: true; autoTransform: true; sourceSize: Qt.size(24, 24); opacity: .35 }
        Image { id: im; anchors.fill: parent; asynchronous: true; autoTransform: true; sourceSize: Qt.size(1440, 1440); fillMode: Math.abs(Math.log(implicitWidth / Math.max(1, implicitHeight) * height / width)) < .5 ? Image.PreserveAspectCrop : Image.PreserveAspectFit
            scale: 1.02 + .1 * i.k; transform: Translate { x: [1, -1, .5, -.5][i.jeito] * 26 * (i.k - .5); y: [.4, -.4, 1, -1][i.jeito] * 26 * (i.k - .5) } }
        NumberAnimation { id: anda; target: i; property: "k"; from: 0; to: 1; duration: 9000; running: false } }
    Lado { id: a1; vez: s.um } Lado { id: b1; vez: !s.um }
    // so troca quando a proxima ja carregou; a que estragou e pulada
    Timer { id: espera; interval: 60; repeat: true; onTriggered: { var q = s.um ? b1 : a1; if (q.pronta === Image.Ready) { stop(); s.um = !s.um } else if (q.pronta === Image.Error) { stop(); s.passa() } } }
    Timer { interval: 6000; repeat: true; running: s.aberto && s.lista.length > 1; onTriggered: s.passa() }
    MouseArea { anchors.fill: parent; enabled: s.aberto; onClicked: s.aberto = false; onWheel: {} } }
