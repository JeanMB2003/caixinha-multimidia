import QtQuick
import QtMultimedia
// um tocador de gravacao. So diz "pronto" com o primeiro quadro na mao; ate la quem esta na frente continua a vista
Item { id: t
    property real de: 0              // de que horario e o comeco do video
    property var pedacos: []         // o Frigate pula os buracos: aqui se volta para a hora de verdade
    property bool pronto: false
    property real pula: 0            // o video vem com uns segundos de sobra na frente: sem isso a imagem so aparece no proximo quadro inteiro (ate 5 s)
    property bool mudo: true
    property bool tocando: mp.playbackState === MediaPlayer.PlayingState
    readonly property alias tamanho: vo.sourceRect
    property bool segura: false      // no fim fica no ultimo quadro (sem isso o tocador apaga a imagem e fica tudo preto)
    signal chegou()
    signal falhou()
    signal acabou()
    readonly property real relogio: { var s = mp.position / 1000; for (var p of pedacos) { var i = Math.max(p[0], de), d = p[1] - i; if (d <= 0) continue; if (s <= d) return i + s; s -= d } return de + mp.position / 1000 }
    function abre(url, inicio, ps, sobra) { pronto = false; pula = sobra * 1000; de = inicio; pedacos = ps; mp.source = url; mp.play() }
    function larga() { pronto = false; mp.stop(); mp.source = "" }
    function troca() { if (tocando) mp.pause(); else mp.play() }
    function pausa() { mp.pause() }
    function anda(s) { mp.position = Math.max(0, Math.min(mp.duration - 500, mp.position + s * 1000)) }
    MediaPlayer { id: mp; loops: t.segura ? MediaPlayer.Infinite : 1; videoOutput: vo; audioOutput: AudioOutput { muted: t.mudo }
        onErrorOccurred: if (source != "") t.falhou()
        onMediaStatusChanged: if (mediaStatus === MediaPlayer.LoadedMedia && t.pula) position = t.pula; else if (mediaStatus === MediaPlayer.EndOfMedia) t.acabou() }
    Timer { interval: 200; repeat: true; running: t.segura && t.pronto; onTriggered: if (mp.duration > 0 && mp.position > mp.duration - 60) { stop(); t.acabou() } }
    VideoOutput { id: vo; anchors.fill: parent; fillMode: VideoOutput.PreserveAspectCrop }
    Connections { target: vo.videoSink; function onVideoFrameChanged() { if (!t.pronto && mp.source != "" && mp.position >= Math.max(1, t.pula - 100) && vo.sourceRect.width > 0) { t.pronto = true; t.chegou() } } }
}
