import QtQuick
import ".."
import "../pecas"
import "../arquivos" as Ar
// fotos separadas por dia, em mosaico: a mais nova do dia aparece grande. Segurar (ou botao direito) escolhe
Item { id: g; property bool noFloat: false; property bool volta: true; property var sel: []; signal saiu()
    readonly property int cols: Math.max(3, Math.floor(width / 168)); readonly property real vao: 6; readonly property real lado: (width - vao * (cols - 1)) / cols
    readonly property string js: ft.dias; readonly property var todas: { var r = []; for (var d of JSON.parse(js)) r = r.concat(d.l); return r }
    property var linhas: []
    onJsChanged: monta(); onColsChanged: monta(); Component.onCompleted: { ft.le(); monta() } onVisibleChanged: if (visible) ft.le(); else sel = []
    // cada linha da lista: um titulo de dia, um mosaico (uma grande e as outras em volta) ou uma fileira
    function monta() { var y = vi.contentY, r = []
        for (var d of JSON.parse(js)) { r.push({ dia: d.n, q: d.l.length }); var i = 0, grande = d.l.length > 2 && cols > 2, peq = (cols - 2) * 2
            if (grande) { r.push({ grande: d.l[0], l: d.l.slice(1, 1 + peq) }); i = 1 + peq }
            for (; i < d.l.length; i += cols) r.push({ l: d.l.slice(i, i + cols) }) }
        linhas = r; sel = sel.filter(s => todas.some(f => f.p === s)); vi.contentY = Math.max(0, Math.min(y, vi.contentHeight - vi.height)) }
    function marca(f) { sel = sel.indexOf(f.p) >= 0 ? sel.filter(x => x !== f.p) : sel.concat([f.p]) }
    function lugar(p) { for (var i = 0; i < vi.contentItem.children.length; i++) { var c = vi.contentItem.children[i]; var q = c.acha ? c.acha(p) : null; if (q) { var o = q.mapToItem(raiz, 0, 0); return o.y > -q.height && o.y < raiz.height ? Qt.rect(o.x, o.y, q.width, q.height) : null } } return null }
    component Quadro: Item { id: q; property var f; readonly property bool on: !!f && g.sel.indexOf(f.p) >= 0
        opacity: fotoItem.voando === (f ? f.p : "-") ? 0 : 1
        Ar.Miniatura { anchors.fill: parent; anchors.margins: q.on ? 9 : 0; Behavior on anchors.margins { NumberAnimation { duration: 130 } } p: q.f ? q.f.p : ""; t: "img"; raio: q.width > g.lado + 9 ? 18 : 12; scale: mq.pressed ? .96 : 1; Behavior on scale { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } } }
        Rectangle { visible: q.on; anchors.fill: parent; radius: 14; color: "transparent"; border.width: 3; border.color: raiz.realce }
        Icone { visible: g.sel.length > 0; x: 10; y: 10; text: q.on ? "check_circle" : "radio_button_unchecked"; tam: 24; color: q.on ? raiz.realce : "white" }
        MouseArea { id: mq; anchors.fill: parent; pressAndHoldInterval: 450; acceptedButtons: Qt.LeftButton | Qt.RightButton; property bool seg; onPressed: seg = false; onPressAndHold: { seg = true; g.marca(q.f) }
            onClicked: e => { if (seg) return; if (g.sel.length || e.button === Qt.RightButton) return g.marca(q.f); var o = q.mapToItem(raiz, 0, 0); fotoItem.abreDe(q.f.p, g.todas, Qt.rect(o.x, o.y, q.width, q.height), g) } } }
    Ar.Cabeca { id: cab; volta: g.volta || g.sel.length > 0; titulo: g.sel.length ? g.sel.length + (g.sel.length > 1 ? " escolhidas" : " escolhida") : g.noFloat ? (g.todas.length + (g.todas.length === 1 ? " foto" : " fotos")) : "Fotos"; sub: g.sel.length || g.noFloat ? "" : g.todas.length === 1 ? "1 foto" : g.todas.length + " fotos"
        onVoltou: if (g.sel.length) g.sel = []; else g.saiu()
        Redondo { visible: !g.sel.length && g.todas.length > 1; icone: "slideshow"; tam: 46; onTocou: passeio.abre(g.todas) }
        Redondo { visible: g.sel.length > 0; icone: "star"; tam: 46; onTocou: { arq.fixa(g.sel); g.sel = [] } }
        Redondo { visible: g.sel.length > 0; icone: "content_copy"; tam: 46; onTocou: { arq.pega(g.sel, false); g.sel = []; raiz.avisa("Agora abra a pasta e toque em Colar") } }
        Redondo { visible: g.sel.length > 0; icone: "delete"; tam: 46; onTocou: { arq.apaga(g.sel); g.sel = [] } } }
    ListView { id: fl; visible: count > 1; y: cab.height; width: parent.width; height: 44; orientation: ListView.Horizontal; spacing: 8; clip: true; boundsBehavior: Flickable.StopAtBounds; model: ft.filtros
        delegate: Rectangle { id: c; required property var modelData; readonly property bool on: ft.filtro === modelData[0]; width: Math.min(220, tc.implicitWidth + 32); height: 40; radius: 20; color: on ? raiz.realce : Qt.rgba(1, 1, 1, mc.pressed ? .24 : .12); Behavior on color { ColorAnimation { duration: 160 } }
            Txt { id: tc; anchors.centerIn: parent; width: Math.min(implicitWidth, 188); text: c.modelData[1]; tam: 14; font.weight: Font.DemiBold; color: c.on ? raiz.sobreRealce : "white" } MouseArea { id: mc; anchors.fill: parent; onClicked: { vi.contentY = 0; ft.filtra(c.modelData[0]) } } } }
    ListView { id: vi; y: cab.height + (fl.visible ? 52 : 0); width: parent.width; height: parent.height - y; clip: true; boundsBehavior: Flickable.StopAtBounds; bottomMargin: 110; cacheBuffer: 900; model: g.linhas
        delegate: Item { id: l; required property var modelData; readonly property var d: modelData; readonly property int c0: d.grande ? 2 : 0; width: vi.width; height: d.dia ? 48 : d.grande ? 2 * g.lado + 2 * g.vao : g.lado + g.vao
            function acha(p) { if (d.dia) return null; if (d.grande && d.grande.p === p) return gr; for (var i = 0; i < rp.count; i++) if (d.l[i].p === p) return rp.itemAt(i); return null }
            Txt { visible: !!l.d.dia; x: 2; y: 16; text: l.d.dia || ""; tam: 17; font.weight: Font.DemiBold } Txt { visible: !!l.d.dia; anchors.right: parent.right; y: 19; text: l.d.q || ""; tam: 13; opacity: .6 }
            Quadro { id: gr; visible: !!l.d.grande; width: 2 * g.lado + g.vao; height: width; f: l.d.grande || null }
            Repeater { id: rp; model: l.d.dia ? [] : l.d.l; Quadro { required property var modelData; required property int index; readonly property int cs: g.cols - l.c0; f: modelData; width: g.lado; height: g.lado; x: (l.c0 + index % cs) * (g.lado + g.vao); y: Math.floor(index / cs) * (g.lado + g.vao) } } } }
    Column { visible: !g.todas.length; anchors.centerIn: parent; spacing: 12; Icone { anchors.horizontalCenter: parent.horizontalCenter; text: ft.lida ? "photo_library" : "hourglass_empty"; tam: 80; opacity: .5 }
        Txt { anchors.horizontalCenter: parent.horizontalCenter; opacity: .75; text: ft.lida ? "Nenhuma foto por aqui" : "Procurando as fotos…" } } }
