import QtQuick
Item { id: p; Cartaz {}
    readonly property var ids: w.cfg.aparelhos.length ? w.cfg.aparelhos : Object.keys(raiz.aparelhos).filter(e => e.startsWith("light.")).slice(0, 6)
    readonly property bool quadros: w.cfg.jeito === "quadros"
    readonly property int cols: w.cfg.colunas || (quadros ? Math.max(2, Math.floor((width - 20) / 140)) : width > 420 ? 2 : 1)
    readonly property int linhas: Math.ceil(ids.length / cols)
    readonly property real topo: w.cfg.titulo ? 56 : 14
    readonly property real lh: Math.max(quadros ? 92 : 46, Math.min(quadros ? 150 : 84, (height - topo - 14 - (linhas - 1) * 8) / Math.max(1, linhas)))
    WTxt { visible: !!w.cfg.titulo; x: 18; y: 16; text: "Casa"; t: 16; font.weight: Font.DemiBold }
    WTxt { visible: !!w.cfg.titulo && width > 0; anchors.right: parent.right; anchors.rightMargin: 18; y: 18; t: 13; color: w.ac; readonly property int n: p.ids.filter(e => raiz.aparelhos[e] && raiz.aparelhos[e].on).length; text: n === 1 ? "1 ligado" : n ? n + " ligados" : "Tudo desligado" }
    WTxt { visible: !p.ids.length; x: 18; y: p.topo; text: "Procurando o " + wd.casaDe + "…"; t: 15; opacity: .7 }
    Flickable { x: 14; y: p.topo; width: p.width - 28; height: p.height - y - 14; contentHeight: g.height; clip: true; interactive: contentHeight > height + 1; boundsBehavior: Flickable.StopAtBounds
        Grid { id: g; columns: p.cols; spacing: 8; Repeater { id: fm1; readonly property var de: p.ids; model: de.length; Aparelho { required property int index; readonly property string modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ""; eid: modelData; width: (p.width - 28 - (p.cols - 1) * 8) / p.cols; height: p.lh } } } } }
