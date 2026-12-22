import QtQuick
// tempo da musica: fio fino com os minutos embaixo, so na coluna do nome (como na 1.0)
Item { id: c
    readonly property real dur: cx.faixa.dur || 0
    readonly property bool minutos: w.cfg.minutos !== false && dur > 0
    function mmss(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) }
    height: 16 + (minutos ? 13 : 0); opacity: dur > 0 ? 1 : .45
    WLinha { id: tm; fina: true; aoVivo: false; width: c.width; height: 16; enabled: c.dur > 0; valor: c.dur ? Math.min(1, (cx.faixa.pos || 0) / c.dur) : 0; onMudou: v => cx.vaiPara(v * c.dur) }
    WTxt { visible: c.minutos; y: 14; t: 11.5; opacity: .75; text: c.mmss(tm.v * c.dur) }
    WTxt { visible: c.minutos; y: 14; t: 11.5; opacity: .75; anchors.right: parent.right; text: c.mmss(c.dur) } }
