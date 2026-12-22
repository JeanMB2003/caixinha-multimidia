import QtQuick
Column { id: c; property real t: 17; property int al: Text.AlignLeft; spacing: 1
    WTxt { width: c.width; horizontalAlignment: c.al; text: cx.faixa.titulo || "Nada tocando"; t: c.t; font.weight: Font.DemiBold }
    WTxt { width: c.width; horizontalAlignment: c.al; text: cx.faixa.artista || cx.faixa.nome || "Na caixinha"; t: c.t * .8; opacity: .75 } }
