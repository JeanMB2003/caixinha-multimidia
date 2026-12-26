import QtQuick
import ".."
import "../arquivos" as Ar
// continuar assistindo: o ultimo video visto (ou o mais novo) grande, e os outros embaixo quando cabe
Item { id: r0; Cartaz {}
    readonly property var l: { var a = gd.w.videos.slice(), u = vid.ultimo; if (u) a.sort((x, y) => (y.p === u) - (x.p === u)); return a }
    readonly property var f: l[0] || null; readonly property real parte: f ? vid.partes[f.p] || 0 : 0
    readonly property int filas: Math.max(0, Math.floor((height - 200) / 62)); readonly property real alto: height - 24 - (filas && l.length > 1 ? Math.min(filas, l.length - 1) * 62 + 6 : 0)
    Column { visible: !r0.f; anchors.centerIn: parent; spacing: 8; WIcone { text: "movie"; tam: 44; opacity: .7; anchors.horizontalCenter: parent.horizontalCenter } WTxt { t: 14; opacity: .75; text: "Nenhum vídeo ainda" } }
    Item { visible: !!r0.f; x: 12; y: 12; width: r0.width - 24; height: r0.alto
        Ar.Miniatura { anchors.fill: parent; raio: Math.max(8, w.cfg.canto - 10); t: "vid"; tempo: true; p: r0.f ? r0.f.p : "" }
        Rectangle { width: parent.width; height: 58; anchors.bottom: parent.bottom; radius: Math.max(8, w.cfg.canto - 10); gradient: Gradient { GradientStop { position: 0; color: "#00000000" } GradientStop { position: 1; color: "#D9000000" } }
            Txt { x: 14; y: 20; width: parent.width - 80; tam: 15 * w.et; font.weight: Font.DemiBold; text: r0.f ? r0.f.n.replace(/\.[^.]+$/, "") : "" } Rectangle { visible: r0.parte > 0; x: 14; y: 47; width: parent.width - 28; height: 4; radius: 2; color: "#59FFFFFF"; Rectangle { width: parent.width * r0.parte; height: 4; radius: 2; color: w.ac } } }
        MouseArea { anchors.fill: parent; enabled: !w.amostra; onClicked: raiz.abreArq(r0.f.p) } }
    Column { x: 12; y: 12 + r0.alto + 6; width: r0.width - 24; Repeater { model: r0.f ? r0.l.slice(1, 1 + r0.filas) : []
        Item { id: li; required property var modelData; width: parent.width; height: 62; Ar.Miniatura { width: 84; height: 50; y: 6; raio: 10; t: "vid"; p: li.modelData.p }
            Column { x: 96; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter; WTxt { width: parent.width; t: 14; font.weight: Font.DemiBold; text: li.modelData.n.replace(/\.[^.]+$/, "") } WTxt { t: 12; opacity: .75; text: li.modelData.g + " · " + li.modelData.q } } MouseArea { anchors.fill: parent; enabled: !w.amostra; onClicked: raiz.abreArq(li.modelData.p) } } } } }
