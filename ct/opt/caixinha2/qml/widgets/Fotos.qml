import QtQuick
import ".."
// porta-retrato: as fotos vao passando com uma dissolvida. Tocar abre a foto; nas beiradas, volta e avanca
Item { id: p
    readonly property var l: gd.w[w.cfg.fotos] || []
    property var fila: []; property int k: 0; property bool lado: false      // qual das duas imagens esta na frente
    readonly property string atual: fila.length ? fila[k % fila.length] : ""
    readonly property string chaveL: l.join("\n") + w.cfg.mistura
    onChaveLChanged: refaz(); Component.onCompleted: refaz()
    function refaz() { var a = l.slice(), era = atual; if (w.cfg.mistura) for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t } fila = a; k = Math.max(0, a.indexOf(era)); mostra() }
    function mostra() { var q = lado ? i1 : i2, u = atual ? arq.url(atual) : ""; if (!u) { i1.source = ""; i2.source = ""; return } if ((lado ? i2 : i1).source == u) return; q.source = u; if (q.status === Image.Ready) lado = !lado }
    function passa(d) { if (fila.length < 2) return; k = (k + d + fila.length) % fila.length; mostra(); tq.restart() }
    component Im: Image { anchors.fill: parent; asynchronous: true; autoTransform: true; fillMode: w.cfg.encaixa ? Image.PreserveAspectFit : Image.PreserveAspectCrop; sourceSize.width: Math.ceil(p.width / 200) * 400; Behavior on opacity { NumberAnimation { duration: 700 } } }
    Recorte { anchors.fill: parent; raio: w.raio; Rectangle { anchors.fill: parent; color: "#14101C" }
        Im { id: i2; opacity: p.lado ? 0 : 1; onStatusChanged: if (status === Image.Ready && p.lado) p.lado = false; else if (status === Image.Error) p.passa(1) }
        Im { id: i1; opacity: p.lado ? 1 : 0; onStatusChanged: if (status === Image.Ready && !p.lado) p.lado = true; else if (status === Image.Error) p.passa(1) }
        Column { visible: !p.fila.length; anchors.centerIn: parent; width: parent.width - 32; spacing: 8; Icone { text: "photo_library"; tam: 44; opacity: .7; anchors.horizontalCenter: parent.horizontalCenter } Txt { width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; horizontalAlignment: Text.AlignHCenter; tam: 14; opacity: .75; text: w.cfg.fotos === "fixos" ? "Favorite fotos no Arquivos para elas passarem aqui" : w.cfg.fotos === "capturas" ? "Nenhuma captura ainda" : "Ponha fotos na pasta Imagens" } }
        Rectangle { visible: w.cfg.nomeFoto && !!p.atual && p.height > 110; width: parent.width; height: 40; anchors.bottom: parent.bottom; color: "#8C000000"; Txt { x: 16; width: parent.width - 32; anchors.verticalCenter: parent.verticalCenter; tam: 14; text: p.atual.split("/").pop().replace(/\.[^.]+$/, "") } } }
    Timer { id: tq; interval: w.cfg.cada * 1000; repeat: true; running: w.vivo && w.cfg.cada > 0 && p.fila.length > 1; onTriggered: p.passa(1) }
    MouseArea { anchors.fill: parent; enabled: !w.amostra; onClicked: e => { if (!p.atual) { arq.vai("imagens"); raiz.mostra("arquivos", "cheia") } else if (e.x < p.width * .22) p.passa(-1); else if (e.x > p.width * .78) p.passa(1); else raiz.abreArq(p.atual) } } }
