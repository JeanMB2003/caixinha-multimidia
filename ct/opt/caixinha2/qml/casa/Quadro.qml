import QtQuick
import ".."
// um aparelho: aceso fica na cor do tema. Com altura, icone em cima e nome centrado; baixinho ou largo, em linha, com o brilho num fio embaixo. O nome quebra em quantas linhas couberem, nunca corta
Rectangle { id: q; property var dado: ({}); property string ident: dado.ident || dado.id || ""; property bool apertado: false; property bool toca: false; property real sobra: 0; signal segurou()
    property string extra; property string embaixo      // extra: o consumo, depois do estado. embaixo: no lugar do estado
    property var outro: null      // o que nao e aparelho da lista (a camera) manda os dados prontos
    readonly property var a: outro || raiz.aparelhos[ident] || ({ nome: "Não encontrado", estado: "", ic: "help" })
    readonly property color tinta: a.on ? raiz.sobreRealce : "white"; readonly property bool pe: width < 190 && height > 70; readonly property bool grande: height > 150
    radius: 18; color: a.on ? raiz.realce : Qt.rgba(1, 1, 1, apertado || m.pressed ? .2 : .10); opacity: a.fora ? .5 : 1; Behavior on color { ColorAnimation { duration: 140 } }
    Icone { id: ic; text: q.a.ic || "devices"; tam: q.grande ? 40 : 25; color: q.tinta; x: q.pe || q.grande ? (q.width - width) / 2 : 15; y: q.pe || q.grande ? (q.height - height - tx.height - 4) / 2 : (q.height - height) / 2 }
    Column { id: tx; x: q.pe || q.grande ? 6 : 50; width: q.width - x - (q.pe || q.grande ? 6 : 10 + q.sobra); y: q.pe || q.grande ? ic.y + ic.height + 4 : (q.height - (fio.visible ? 12 : 0) - height) / 2
        Txt { id: tn; width: parent.width; text: q.a.nome || ""; wrapMode: Text.Wrap; maximumLineCount: q.pe || q.grande ? Math.max(2, Math.floor((q.height - ic.height - 14) / (font.pixelSize * 1.27))) : 2; lineHeight: .92; tam: q.pe && q.width < 150 ? 13 : q.pe || q.sobra ? 14 : 15; font.weight: Font.DemiBold; color: q.tinta; horizontalAlignment: q.pe || q.grande ? Text.AlignHCenter : Text.AlignLeft }
        // no quadro pequeno, com titulo de 2 linhas, a cor ja diz se esta ligado; o resto (portao, clima) sempre mostra
        Txt { visible: !q.pe || tn.lineCount < 2 || q.height - ic.height - tn.height > 34 || ["light", "switch", "fan", "scene", "script", "button", "input_button", "input_boolean"].indexOf(q.a.dom) < 0; width: parent.width; text: q.embaixo || (q.a.estado || "") + (q.a.on && q.a.regula && q.a.brilho ? " · " + q.a.brilho + "%" : "") + (q.extra ? " · " + q.extra : ""); tam: q.pe ? 12 : 13; opacity: .8; color: q.tinta; horizontalAlignment: q.pe || q.grande ? Text.AlignHCenter : Text.AlignLeft } }
    Rectangle { id: fio; visible: !q.pe && !q.grande && !!q.a.on && !!q.a.regula && !!q.a.brilho; x: 14; width: q.width - 28; height: 4; radius: 2; y: q.height - 10; color: Qt.alpha(q.tinta, .2); Rectangle { width: parent.width * Math.min(100, q.a.brilho || 0) / 100; height: 4; radius: 2; color: q.tinta } }
    MouseArea { id: m; anchors.fill: parent; enabled: q.toca; pressAndHoldInterval: 420; onClicked: raiz.tocaAparelho(q.ident); onPressAndHold: q.segurou() } }
