import QtQuick
import ".."
// aparelho na lista: tocar liga, ou abre a pagina de quem nao e luz nem tomada; a paleta (ou segurar) abre a pagina. Arrumando, tocar abre os ajustes e o pino poe no deck
Item { id: c; property string ident; property bool editando: false
    readonly property bool eletrico: !/^(cam|ap):/.test(ident); readonly property var a: eletrico ? raiz.aparelhos[ident] || ({}) : pn.quadro(ident); readonly property bool fixo: pn.noDeck.indexOf(ident) >= 0
    readonly property bool paleta: !editando && a.dom === "light" && !a.fora && !!(a.regula || a.quente || a.colorida); readonly property bool seta: !editando && !eletrico; readonly property color tinta: a.on ? raiz.sobreRealce : "white"
    height: 78
    Quadro { anchors.fill: parent; ident: c.eletrico ? c.ident : ""; outro: c.eletrico ? null : c.a; extra: c.eletrico ? pn.consumo(c.ident) : ""; embaixo: c.editando ? pn.oQueE(c.ident) : ""; apertado: mc.pressed; sobra: c.paleta || c.editando ? 38 : c.seta ? 24 : 0 }
    Icone { visible: c.seta; text: "chevron_right"; tam: 24; color: c.tinta; opacity: c.a.fora ? .5 : 1; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter }
    MouseArea { id: mc; anchors.fill: parent; pressAndHoldInterval: 420; onClicked: if (c.editando) pn.abre(c.ident, "ajustes"); else pn.toca(c.ident); onPressAndHold: if (!c.editando) pn.abre(c.ident) }
    Rectangle { visible: c.paleta || c.editando; width: 40; height: 40; radius: 20; anchors.right: parent.right; anchors.rightMargin: 9; anchors.verticalCenter: parent.verticalCenter; color: c.a.on ? Qt.rgba(0, 0, 0, mp.pressed ? .24 : .12) : Qt.rgba(1, 1, 1, mp.pressed ? .24 : .10)
        Icone { anchors.centerIn: parent; text: c.editando ? "push_pin" : "palette"; tam: 21; color: c.tinta; opacity: c.editando && !c.fixo ? .45 : 1; rotation: c.editando && !c.fixo ? 40 : 0 }
        MouseArea { id: mp; anchors.fill: parent; anchors.margins: -9; onClicked: if (c.editando) pn.pino(c.ident); else pn.abre(c.ident) } } }
