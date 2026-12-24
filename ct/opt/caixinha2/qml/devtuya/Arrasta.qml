import QtQuick
import ".."
// barra cheia que so manda ao soltar: o aparelho nao aguenta um pedido por ponto do dedo
Barrona { id: b; property real atual: 0; property real alvo: -1; signal soltou(real v)
    width: parent ? parent.width : 400; height: 54; raio: 20; minimo: .01; opacity: enabled ? 1 : .5; valor: alvo >= 0 ? alvo : atual
    onAtualChanged: if (!mexendo) alvo = -1
    function vai() { if (alvo < 0) return; soltou(alvo); solta.restart() }
    onMudou: v => { alvo = v; solta.stop(); if (!mexendo) roda.restart() }      // roda do mouse: espera ela parar
    onMexendoChanged: if (!mexendo) vai()
    Timer { id: roda; interval: 250; onTriggered: b.vai() } Timer { id: solta; interval: 4000; onTriggered: b.alvo = -1 } }
