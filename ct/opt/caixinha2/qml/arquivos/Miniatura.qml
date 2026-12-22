import QtQuick
import QtQuick.Effects
import ".."
import "Tipos.js" as T
// foto, quadro do video, capa da musica; ou o icone do tipo. O resto do que se sabe do arquivo (duracao) sai em "dur"
Item { id: m; property string p; property string t: "arq"; property real raio: 14; property real ic: Math.min(width, height) * .5; property bool tempo: false
    property string capa; property real dur: 0
    function poe(j) { if (!j) return; var d = JSON.parse(j); capa = d.img; dur = d.d }
    function ve() { capa = ""; dur = 0; if (!p) return; if (t === "img") capa = arq.url(p); else if (t === "vid" || t === "mus") poe(arq.capa(p)) }
    onPChanged: ve(); Component.onCompleted: ve()
    Connections { target: arq; enabled: m.t === "vid" || m.t === "mus"; function onCapaPronta(p, d) { if (p === m.p) m.poe(d) } }
    Rectangle { anchors.fill: parent; radius: m.raio; color: T.de(m.t)[1]; visible: im.status !== Image.Ready
        Icone { anchors.centerIn: parent; text: T.de(m.t)[0]; tam: m.ic } }
    Rectangle { id: molde; anchors.fill: parent; radius: m.raio; visible: false; layer.enabled: true }
    Image { id: im; anchors.fill: parent; source: m.capa; asynchronous: true; autoTransform: true; fillMode: Image.PreserveAspectCrop; sourceSize.width: Math.max(160, Math.ceil(m.width / 160) * 320); smooth: true; visible: status === Image.Ready
        layer.enabled: visible && m.raio > 0; layer.effect: MultiEffect { maskEnabled: true; maskSource: molde; maskThresholdMin: .5; maskSpreadAtMin: 1; autoPaddingEnabled: false } }
    Rectangle { visible: m.t === "vid" && im.visible; width: m.tempo ? 44 : 26; height: width; radius: width / 2; color: "#99000000"; anchors.centerIn: parent; Icone { anchors.centerIn: parent; text: "play_arrow"; tam: parent.width * .62 } }
    Rectangle { visible: m.tempo && m.dur > 0; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; width: tx.width + 12; height: 20; radius: 8; color: "#B3000000"; Txt { id: tx; anchors.centerIn: parent; tam: 12; text: T.tempo(m.dur) } } }
