import QtQuick
import ".."
SoltoBase { id: s; readonly property int k: cx.cameras.findIndex(c => c.id === w.cfg.camera); nome: k >= 0 ? cx.cameras[k].nome : "Câmera"
    Recorte { anchors.fill: parent; raio: width / 2; Rectangle { anchors.fill: parent; color: "#078A7B"; Icone { text: "videocam"; anchors.centerIn: parent; tam: s.bola * .5 } }
        Foto { anchors.fill: parent; url: s.k >= 0 ? cx.cameras[s.k].url : ""; cada: 60000; alt: 180; visible: w.vivo || w.amostra } }
    Rectangle { anchors.fill: parent; radius: width / 2; color: "transparent"; border.width: 2; border.color: "white" }
    onTocou: { raiz.camera = Math.max(0, k); raiz.mostra("cameras", "cheia") } }
