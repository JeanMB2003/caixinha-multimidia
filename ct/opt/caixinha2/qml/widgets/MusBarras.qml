import QtQuick
// as barras escolhidas em Personalizar, uma embaixo da outra
Column { id: c; property bool tempo: w.cfg.barras === "tempo" || w.cfg.barras === "dois"; property bool som: w.cfg.barras === "vol" || w.cfg.barras === "dois"
    MusTempo { visible: c.tempo; width: c.width }
    MusSom { visible: c.som; width: c.width } }
