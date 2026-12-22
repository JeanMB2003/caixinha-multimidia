import QtQuick
// player dentro de um grupo. Baixo: capa ao lado dos nomes e botoes embaixo. Alto: capa grande no meio
Item { id: p
    readonly property bool alto: height >= 260
    readonly property real cp: alto ? Math.min(height - 146 - (barras ? ba.height + 8 : 0), width * .6, 220) : Math.min(84, height - 66 - 14)
    readonly property bool barras: w.cfg.barras !== "nada" && height >= (alto ? 290 : 150) + ba.height
    readonly property real so: barras ? ba.height + 8 : 0
    readonly property real bloco: (alto ? cp + 12 + nm.height + 14 + bt.height : cp + 14 + bt.height) + so
    readonly property real y0: (height - bloco) / 2
    // na linha, capa + nomes ficam juntos no meio, sem um buraco entre eles
    readonly property real nomes: Math.min(width - cp - 14, Math.max(90, medida.width))
    readonly property real x0: alto ? (width - cp) / 2 : (width - cp - 14 - nomes) / 2
    Column { id: medida; visible: false; WTxt { text: cx.faixa.titulo || "Nada tocando"; t: 18; font.weight: Font.DemiBold } WTxt { text: cx.faixa.artista || cx.faixa.nome || "Na caixinha"; t: 14 } }
    MusBarras { id: ba; visible: p.barras; x: 10; width: p.width - 20; y: p.y0 + p.bloco - height }
    Capa { x: p.x0; y: p.y0; width: p.cp; height: p.cp; raio: p.alto ? 20 : 16 }
    MusNomes { id: nm; t: 18; al: p.alto ? Text.AlignHCenter : Text.AlignLeft; x: p.alto ? 0 : p.x0 + p.cp + 14; width: p.alto ? p.width : p.nomes; y: p.alto ? p.y0 + p.cp + 12 : p.y0 + (p.cp - height) / 2 }
    MusBotoes { id: bt; tam: 48; anchors.horizontalCenter: parent.horizontalCenter; y: p.y0 + p.bloco - p.so - height } }
