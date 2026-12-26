import QtQuick
// a abertura nos outros monitores: a mesma imagem, no mesmo instante da Caixinha (Logo.qml), que decide quando ela comeca e termina
Item { id: sg; property var dona; readonly property bool indo: !!dona && dona.indo
    visible: indo; onIndoChanged: acerta(); Component.onCompleted: acerta()
    function acerta() { danca.stop(); if (!indo) return; sh.t = (Date.now() - dona.desde) / 1000; if (dona.dancando) { danca.from = sh.t; danca.to = sh.t + 60; danca.restart() } }
    readonly property bool dancando: !!dona && dona.dancando; onDancandoChanged: if (!dancando) danca.stop()
    ShaderEffect { id: sh; anchors.fill: parent; blending: true; property real t: 0; property real junta: sg.dona ? sg.dona.junta : 0; property real bate: sg.dona ? sg.dona.bate : 0; property real abre: sg.dona ? sg.dona.abre : 0; property real pronto: sg.dona ? sg.dona.pronto : 0
        property size tam: Qt.size(width, height); fragmentShader: Qt.resolvedUrl("logo.qsb"); onStatusChanged: if (status === ShaderEffect.Error) sg.dona = null }
    UniformAnimator { id: danca; target: sh; uniform: "t"; duration: 60000 }
    FrameAnimation { running: sg.indo && !danca.running; onTriggered: sh.t += Math.min(.05, frameTime) }
    MouseArea { anchors.fill: parent; enabled: sg.indo && sg.dona.cobre; onClicked: sg.dona.pula(); onWheel: {} } }
