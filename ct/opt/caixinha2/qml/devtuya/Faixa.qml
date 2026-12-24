import QtQuick
// faixa de temperatura ou de cor, com a bola. So manda ao soltar
Rectangle { id: f; property bool cor: false; property bool ativa: true; property real atual: 0; property real alvo: -1; readonly property real v: alvo >= 0 ? alvo : atual; signal soltou(real v)
    width: parent ? parent.width : 400; height: 46; radius: 23; opacity: enabled ? 1 : .5; onAtualChanged: if (!m.pressed) alvo = -1
    gradient: Gradient { orientation: Gradient.Horizontal
        GradientStop { position: 0; color: f.cor ? "#FF0000" : "#FFB055" } GradientStop { position: .167; color: f.cor ? "#FFFF00" : "#FFC683" } GradientStop { position: .333; color: f.cor ? "#00FF00" : "#FFDDB1" }
        GradientStop { position: .5; color: f.cor ? "#00FFFF" : "#FFF3DF" } GradientStop { position: .667; color: f.cor ? "#0000FF" : "#E9E9EA" } GradientStop { position: .833; color: f.cor ? "#FF00FF" : "#D2E0F5" } GradientStop { position: 1; color: f.cor ? "#FF0000" : "#BCD6FF" } }
    Rectangle { visible: f.ativa || f.alvo >= 0; x: 4 + (f.width - 46) * f.v; y: 4; width: 38; height: 38; radius: 19; color: f.cor ? Qt.hsva(Math.min(.999, f.v), 1, 1, 1) : "transparent"; border.width: 4; border.color: f.cor ? "white" : raiz.sobreRealce }
    MouseArea { id: m; anchors.fill: parent; preventStealing: true; function p(x) { solta.stop(); f.alvo = Math.max(0, Math.min(1, (x - 23) / (f.width - 46))) }
        onPressed: e => p(e.x); onPositionChanged: e => p(e.x); onReleased: { f.soltou(f.alvo); solta.restart() } onCanceled: f.alvo = -1 }
    Timer { id: solta; interval: 4000; onTriggered: f.alvo = -1 } }
