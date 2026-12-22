import QtQuick
import "../widgets" as W
// imagem recortada. A miniatura do Frigate pode ainda nao existir quando o aviso chega: mostra a reserva e tenta de novo
W.Recorte { id: r; property string url; property string reserva; property real cantos: height / 2; raio: cantos
    property int vez: 0
    onUrlChanged: vez = 0
    Image { anchors.fill: parent; visible: i.status !== Image.Ready && !!r.reserva; source: visible ? r.reserva : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(320, 320) }
    Image { id: i; anchors.fill: parent; source: r.url ? r.url + (r.vez ? (r.url.indexOf("?") < 0 ? "?" : "&") + "vez=" + r.vez : "") : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(320, 320) }
    Timer { interval: 3000; running: i.status === Image.Error && r.vez < 5 && r.url.startsWith("http"); onTriggered: r.vez++ } }
