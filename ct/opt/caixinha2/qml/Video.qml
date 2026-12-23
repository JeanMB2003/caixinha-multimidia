import QtQuick
import QtMultimedia
import Caixinha
// (nada de propriedade "c" aqui: quem usa este item costuma se chamar c, e "cam: c.a.cam" leria a daqui)
// video ao vivo de uma camera (uma transmissao por camera, dividida entre as telas); a foto cobre ate chegar o primeiro quadro
Item {
    id: v
    property string cam
    property bool ligada: true         // desligada = parada no ultimo quadro
    property alias quadros: k.quadros
    readonly property var dela: cx.cameras.find(x => x.id === cam) || ({})
    clip: true
    readonly property bool dorme: { for (var q = v.parent; q; q = q.parent) if (q.acordada === false) return true; return false }      // pagina da tela inicial ainda deslizando
    readonly property string acesa: visible && ligada && !dorme && dela.rtsp ? cam : ""
    property string contada
    function conta(q) { if (contada) raiz.vivas[contada]--; if (q) raiz.vivas[q] = (raiz.vivas[q] || 0) + 1; contada = q }
    onAcesaChanged: conta(acesa)
    Component.onCompleted: conta(acesa)
    Component.onDestruction: conta("")
    Foto { anchors.fill: parent; url: v.dela.url || ""; cada: 1500; alt: 480; visible: !vo.visible }
    VideoOutput { id: vo; anchors.fill: parent; fillMode: VideoOutput.PreserveAspectCrop; visible: k.vivo && !!v.dela.rtsp }
    Camera { id: k; url: v.visible && v.ligada && !v.dorme ? v.dela.rtsp || "" : ""; saida: vo.videoSink }
}
