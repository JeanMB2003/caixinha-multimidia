import QtQuick
// A abertura: aparece ao ligar e sai assim que a tela inicial esta pronta e correndo lisa (no maximo 5 s). Tocar pula
Item { id: lg; property bool indo: false; property real t: 0; property real junta: 0; property real bate: 0; property real abre: 0; property real pronto: 0
    property int lisos: 0; readonly property bool cobre: indo && abre < .02; signal acabou()
    visible: indo; property real desde: 0; readonly property alias dancando: danca.running      // para os outros monitores (Segue.qml)
    function comeca() { sai.stop(); t = junta = bate = abre = pronto = lisos = 0; sh.t = 0; desde = Date.now(); danca.restart(); indo = true }
    function pula() { if (indo && !sai.running) sai.start() }
    ShaderEffect { id: sh; anchors.fill: parent; blending: true; property real t: 0; property real junta: lg.junta; property real bate: lg.bate; property real abre: lg.abre; property real pronto: lg.pronto; property size tam: Qt.size(width, height)
        fragmentShader: Qt.resolvedUrl("logo.qsb"); onStatusChanged: if (status === ShaderEffect.Error) lg.indo = false }
    // enquanto a caixinha carrega, quem mexe as barras e a linha que desenha: a outra pode parar a vontade.
    // na hora de juntar tudo ja esta livre, e o tempo segue daqui
    UniformAnimator { id: danca; target: sh; uniform: "t"; from: 0; to: 60; duration: 60000 }
    FrameAnimation { running: lg.indo; onTriggered: { lg.t += Math.min(.05, frameTime); if (!danca.running) sh.t += Math.min(.05, frameTime); lg.lisos = frameTime < .04 ? lg.lisos + 1 : 0
        if (!sai.running && ((lg.t > 2.1 && lg.lisos > 12) || lg.t > 5 || elapsedTime > 8)) sai.start() } }
    SequentialAnimation { id: sai
        ScriptAction { script: danca.stop() }
        ParallelAnimation { NumberAnimation { target: lg; property: "pronto"; to: 1; duration: 380; easing.type: Easing.OutCubic } NumberAnimation { target: lg; property: "junta"; to: 1; duration: 640; easing.type: Easing.InOutCubic } }
        NumberAnimation { target: lg; property: "bate"; to: 1; duration: 620; easing.type: Easing.OutCubic }
        NumberAnimation { target: lg; property: "abre"; to: 1; duration: 780; easing.type: Easing.InOutQuad }
        ScriptAction { script: { lg.indo = false; lg.acabou() } } }
    MouseArea { anchors.fill: parent; enabled: lg.cobre; onClicked: lg.pula(); onWheel: {} } }
