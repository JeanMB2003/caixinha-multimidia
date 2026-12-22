import QtQuick
Row { id: b; property real tam: 44; property bool lupa: true; spacing: tam * .22
    WBotao { visible: b.lupa && w.cfg.lupa !== false; icone: "search"; tam: b.tam; onTocou: buscaMus.abre() }
    WBotao { icone: "skip_previous"; tam: b.tam; onTocou: cx.musica("Previous") }
    WBotao { icone: cx.faixa.tocando ? "pause" : "play_arrow"; tam: b.tam; destaque: true; onTocou: cx.musica("PlayPause") }
    WBotao { icone: "skip_next"; tam: b.tam; onTocou: cx.musica("Next") } }
