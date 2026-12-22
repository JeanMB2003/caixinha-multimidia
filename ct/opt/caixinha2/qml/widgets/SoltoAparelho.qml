import QtQuick
import ".."
SoltoBase { id: s; readonly property var a: raiz.aparelhos[w.cfg.aparelho] || null; nome: a ? a.nome : "Aparelho"; sub: a ? a.estado : "Procurando…"
    Rectangle { anchors.fill: parent; radius: width / 2; color: s.a && s.a.on ? raiz.realce : Qt.alpha(raiz.painel, .92); Behavior on color { ColorAnimation { duration: 160 } }
        Text { anchors.centerIn: parent; text: s.a ? s.a.ic : "?"; font.family: "Material Design Icons"; font.pixelSize: s.bola * .5; color: s.a && s.a.on ? raiz.sobreRealce : "white" } }
    onTocou: if (a) raiz.tocaAparelho(w.cfg.aparelho) }
