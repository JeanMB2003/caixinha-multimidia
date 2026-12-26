import QtQuick
import QtMultimedia
import ".."
import "../pecas"
import "../arquivos" as Ar
import "../arquivos/Tipos.js" as T
// Player de video: o video em cima, os outros da pasta embaixo. Na tela cheia, so ele
Item { id: v; property bool cheia: false; property bool leg: true; property bool mostra: true; property string fim: "proximo"; property var vels: [1, 1.25, 1.5, 2, .5, .75]
    // mudou de monitor: a pagina e montada de novo la. O de antes para e solta o arquivo primeiro, e o novo segue do mesmo ponto, tocando ou parado
    readonly property var casa: raiz.casa || raiz; property var jan: null
    function passa() { casa.videoEra = { p: vid.caminho, em: mp.volta > 0 ? mp.volta : mp.parado && !mp.position ? pontoParado : mp.position, toca: toca || (!mp.parado && mp.volta > 0) }; cheia = false; mp.stop(); mp.source = "" }
    onCheiaChanged: if (jan) jan.cheio = cheia      // numa metade, a divisoria vai para o tamanho do video (dividir/Encaixe.qml)
    Connections { target: v.jan; function onCheioChanged() { if (!v.jan.cheio) v.cheia = false } }
    readonly property real em: mp.position; property real pontoParado: 0
    readonly property bool tem: !!vid.caminho; readonly property bool toca: mp.playbackState === MediaPlayer.PlayingState; readonly property real alt: cheia ? height : Math.min(height, Math.max(220, width * .5625))
    readonly property bool naVista: visible && !descansa.aberto
    function alterna() { if (toca) mp.pause(); else { if (cx.faixa.tocando) cx.musica("Pause"); mp.parado = false; mp.play() } acorda() }
    function pula(s) { mp.position = Math.max(0, Math.min(mp.duration, mp.position + s * 1000)); acorda() }
    function acorda() { mostra = true; some.restart() }
    function sai() { if (mp.source != "") vid.parou(mp.position, mp.duration) }
    function troca(p) { sai(); vid.abre(p) }
    onNaVistaChanged: if (!naVista) Qt.callLater(escondeu)
    function escondeu() { if (naVista || !toca || (jan && jan.deveEm !== jan.moraEm)) return; mp.pause(); sai() }      // mudando de monitor ela some por um instante: nao e guardar, e o passa() que conta como estava
    Component.onDestruction: { sai(); if (jan) jan.cheio = false; if (casa && casa.videoVivo === v) casa.videoVivo = null }
    Timer { id: some; interval: 3500; running: v.toca && v.mostra; onTriggered: v.mostra = false }
    Timer { interval: 10000; repeat: true; running: v.toca; onTriggered: v.sai() }
    MediaPlayer { id: mp; property int volta: 0; property bool calado: false; property bool parado: false; property bool posto: false      // veio pausado do outro monitor: a pausa vale depois de carregar, ate alguem tocar
        source: vid.url; videoOutput: vo; audioOutput: AudioOutput { } playbackRate: 1
        onSourceChanged: { if (source == "") return; posto = false; var e = v.casa.videoEra; v.casa.videoEra = null; calado = !!e && e.p === vid.caminho; volta = calado ? e.em : vid.onde; parado = calado && !e.toca; if (parado) { v.pontoParado = e.em; if (mediaStatus === MediaPlayer.LoadedMedia || mediaStatus === MediaPlayer.BufferedMedia) chega(); return } if (source != "") { if (cx.faixa.tocando) cx.musica("Pause"); play(); v.acorda() } }
        function chega() { if (posto) return; posto = true; volta = 0; pause(); position = v.pontoParado }
        onMediaStatusChanged: { if (parado) { if (mediaStatus === MediaPlayer.LoadedMedia) chega(); return }
            if ((mediaStatus === MediaPlayer.LoadedMedia || mediaStatus === MediaPlayer.BufferedMedia) && volta > 0) { position = volta; volta = 0; if (!calado) cx.aviso("Continuando de onde parou") }
            if (mediaStatus === MediaPlayer.EndOfMedia) { vid.parou(0, 0); var n = vid.proximo(); if (v.fim === "repete") { position = 0; play() } else if (v.fim === "proximo" && n) vid.abre(n); else v.mostra = true } }
        onErrorOccurred: (e, t) => { console.log("video:", e); cx.aviso("Não consegui tocar este vídeo") } }
    Connections { target: vid; function onPede(q) { if (q === "tocar") { if (!v.toca) v.alterna() } else if (q === "pausar") mp.pause(); else if (q === "alterna") v.alterna(); else v.pula(parseInt(q)) } }
    Connections { target: cx; function onMusicaMudou() { if (cx.faixa.tocando && v.toca) mp.pause() } }      // a musica comecou: um de cada vez
    Rectangle { anchors.fill: parent; color: "black"; visible: v.cheia }
    Rectangle { id: q; width: v.width; height: v.alt; color: "black"
        VideoOutput { id: vo; anchors.fill: parent; fillMode: VideoOutput.PreserveAspectFit }
        Column { visible: !v.tem; anchors.centerIn: parent; spacing: 10; Icone { anchors.horizontalCenter: parent.horizontalCenter; text: "movie"; tam: 70; opacity: .5 } Txt { text: "Escolha um vídeo"; opacity: .8 } }
        Txt { readonly property var l: { var t = mp.position; for (var x of vid.legendas) if (t >= x[0] && t <= x[1]) return x[2]; return "" } visible: v.leg && !!l; text: l; width: parent.width - 60; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; elide: Text.ElideNone; tam: v.cheia ? 24 : 20; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter
            y: (vo.contentRect.y + vo.contentRect.height) - height - (ct.opacity > 0 && !v.cheia ? 96 : 14); Rectangle { z: -1; anchors.centerIn: parent; width: parent.contentWidth + 24; height: parent.height + 8; radius: 10; color: "#A6000000" } }
        MouseArea { anchors.fill: parent; onClicked: { if (v.mostra) v.mostra = false; else v.acorda() } onDoubleClicked: e => v.pula(e.x < width / 2 ? -10 : 10) }
        Item { id: ct; anchors.fill: parent; opacity: v.tem && (v.mostra || !v.toca) ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 160 } }
            Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#A0000000" } GradientStop { position: .3; color: "#20000000" } GradientStop { position: .6; color: "#20000000" } GradientStop { position: 1; color: "#C0000000" } } }
            Txt { x: 74; y: v.cheia ? 28 : 24; width: dr.x - 84; text: vid.nome; font.weight: Font.DemiBold; tam: 18 }
            Redondo { x: 16; y: v.cheia ? 18 : 14; icone: v.cheia ? "arrow_back" : "folder_open"; tam: 46; onTocou: { if (v.cheia) v.cheia = false; else { arq.vai(vid.caminho.replace(/\/[^\/]*$/, "")); raiz.mostra("arquivos", "cheia") } } }
            Row { id: dr; anchors.right: parent.right; anchors.rightMargin: 16; y: v.cheia ? 18 : 14; spacing: 8; Redondo { visible: vid.legendas.length > 0; icone: "subtitles"; destaque: v.leg; tam: 46; onTocou: v.leg = !v.leg } BotaoTexto { height: 46; texto: String(mp.playbackRate).replace(".", ",") + "x"; onTocou: { mp.playbackRate = v.vels[(v.vels.indexOf(mp.playbackRate) + 1) % v.vels.length]; v.acorda() } } }
            Row { anchors.centerIn: parent; spacing: 34; Redondo { icone: "replay_10"; tam: 60; anchors.verticalCenter: parent.verticalCenter; onTocou: v.pula(-10) } Redondo { icone: v.toca ? "pause" : "play_arrow"; destaque: true; tam: 76; onTocou: v.alterna() } Redondo { icone: "forward_10"; tam: 60; anchors.verticalCenter: parent.verticalCenter; onTocou: v.pula(10) } }
            Deslizante { id: dz; property real alvo: -1; x: 24; width: parent.width - 48; y: parent.height - (v.cheia ? 136 : 92); valor: alvo >= 0 ? alvo : mp.duration > 0 ? mp.position / mp.duration : 0; onMudou: x => { alvo = x; v.acorda() } onMexendoChanged: if (!mexendo && alvo >= 0) { mp.position = alvo * mp.duration; alvo = -1 } }
            Txt { x: 24; y: dz.y + 50; tam: 14; text: T.tempo(dz.valor * mp.duration / 1000) + " / " + T.tempo(mp.duration / 1000) }
            Row { anchors.right: parent.right; anchors.rightMargin: 16; y: dz.y + 40; spacing: 8; Redondo { visible: !raiz.segundo; icone: "picture_in_picture"; tam: 42; onTocou: { v.cheia = false; raiz.abreSolto("video") } } Redondo { visible: !raiz.segundo; icone: "splitscreen"; tam: 42; onTocou: raiz.mostra("video", "cima") } Redondo { icone: v.cheia ? "fullscreen_exit" : "fullscreen"; tam: 42; onTocou: v.cheia = !v.cheia } } } }
    Rola { visible: !v.cheia && v.height - v.alt > 90; x: 22; y: v.alt + 16; width: v.width - 44; height: v.height - y - 8; folga: 90
        Txt { text: v.tem ? "Na mesma pasta" : "Seus vídeos"; tam: 20; font.weight: Font.DemiBold }
        Column { width: parent.width; Repeater { model: v.tem ? vid.lista : v.todos
            Item { id: it; required property var modelData; readonly property bool on: modelData.p === vid.caminho; width: parent.width; height: 90; Rectangle { anchors.fill: parent; anchors.margins: 2; radius: 18; color: it.on ? Qt.alpha(raiz.realce, .3) : Qt.rgba(1, 1, 1, ma.pressed ? .1 : 0) }
                Ar.Miniatura { x: 10; y: 10; width: 124; height: 70; p: it.modelData.p; t: "vid"; tempo: true; ic: 30 } Txt { x: 150; y: 20; width: parent.width - 166; text: it.modelData.n.replace(/\.\w+$/, ""); font.weight: Font.DemiBold } Txt { x: 150; y: 46; tam: 13; opacity: .7; text: it.modelData.g + " · " + (it.on ? "Tocando agora" : it.modelData.q) } MouseArea { id: ma; anchors.fill: parent; onClicked: if (!it.on) v.troca(it.modelData.p) } } } }
        Txt { visible: !v.tem && !v.todos.length; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: .75; text: "Nenhum vídeo ainda. Ponha na pasta Vídeos ou baixe pelo navegador." }
        Caixa { visible: v.tem; Txt { text: "Quando acabar"; height: 38; verticalAlignment: Text.AlignVCenter; font.weight: Font.DemiBold } Fichas { opcoes: [["para", "Parar"], ["proximo", "Tocar o próximo"], ["repete", "Repetir"]]; valor: v.fim; onMudou: x => v.fim = x } Item { width: 1; height: 6 } } }
    property var todos: []
    Component.onCompleted: { casa.videoVivo = v; if (!tem) todos = vid.todos() }
}
