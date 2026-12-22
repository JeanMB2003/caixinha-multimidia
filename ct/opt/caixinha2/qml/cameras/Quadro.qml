import QtQuick
import ".."
import "../widgets" as W
import "Tipos.js" as T
// a imagem grande: ao vivo embaixo, gravacao por cima. Trocar de um para o outro nunca apaga a tela
Item { id: q
    property string cam
    readonly property var cap: gr.cap[cam] || ({})
    property var ev: null
    property real momento: 0         // 0 = ao vivo
    property bool mudo: true
    property bool cheia: false
    onCheiaChanged: raiz.cameraCheia = cheia
    Connections { target: raiz; function onCameraCheiaChanged() { if (!raiz.cameraCheia) q.cheia = false } }
    property bool inteira: false     // tela cheia: mostrar a imagem toda, em vez de encher a altura
    property string estado: ""       // "", abrindo, sem
    property int vez: 0
    property var frente: null
    property var vem: null
    readonly property bool gravado: momento > 0
    readonly property real hora: !gravado ? 0 : frente && !vem ? frente.relogio : momento
    readonly property bool tocando: !!frente && frente.tocando
    signal acabou(real ate)
    signal pip()
    onMomentoChanged: if (!momento) solta()
    onCamChanged: solta()
    function solta() { vez++; ta.larga(); tb.larga(); frente = vem = null; estado = "" }
    property real de1: 0
    property real sobra: 0
    property real ate1: 0
    function toca(t, e) {
        ev = e || null; momento = t; estado = "abrindo"; vem = frente === ta ? tb : ta; vem.larga(); if (frente) frente.pausa()
        sobra = 6; de1 = Math.floor(t) - (e ? 3 : 0) - sobra; ate1 = Math.floor(Math.min(e ? (e.f || T.agora()) + 4 : de1 + 3606, T.agora() - 5)); gr.pedacos(++vez, cam, de1, ate1) }
    Connections { target: gr; function onPedacosChegaram(v, j) { if (v !== q.vez || !q.vem) return; var l = j ? JSON.parse(j) : null
        if (!l || !l.length) { q.estado = l ? "sem" : "erro"; return } q.vem.abre(gr.url("/vod/" + q.cam + "/start/" + q.de1 + "/end/" + q.ate1 + "/master.m3u8"), q.de1, l, q.sobra) } }
    function chegou(t) { if (t !== vem) return; var v = frente; frente = t; vem = null; estado = ""; if (v) v.larga() }
    function falhou(t) { if (t === vem) estado = "erro" }
    function fim(t) { if (t === frente && !ev) acabou(ate1) }
    function pausa() { if (frente) frente.troca() }
    function anda(s) { if (frente) frente.anda(s) }
    function poeSom() { mudo = !mudo; gr.ouve(!mudo && !gravado && visible ? cam : "") }
    onGravadoChanged: gr.ouve(!mudo && !gravado && visible ? cam : "")
    onVisibleChanged: { if (!visible) { cheia = false; gr.ouve(""); if (frente) frente.pausa() } }
    Component.onDestruction: gr.ouve("")
    Connections { target: gr; function onSomMudou() { if (!gr.ouvindo && !q.gravado) q.mudo = true } }

    Item { id: palco; parent: q.cheia ? raiz : q; z: q.cheia ? 8.3 : 0; width: parent.width; height: parent.height; clip: true; visible: q.visible
        Rectangle { anchors.fill: parent; color: "black"; visible: q.cheia; MouseArea { anchors.fill: parent; onWheel: {} } }
        W.Recorte { anchors.fill: parent; raio: q.cheia ? 0 : 20
            Rectangle { anchors.fill: parent; color: q.cheia ? "black" : "#14171F" }
            Flickable { id: rola; anchors.fill: parent; interactive: q.cheia && !q.inteira; boundsBehavior: Flickable.StopAtBounds; contentWidth: im.width; contentHeight: height
                Item { id: im; readonly property bool enche: q.cheia && !q.inteira; width: enche ? rola.height * 16 / 9 : rola.width; height: enche ? rola.height : width * 9 / 16; y: (rola.height - height) / 2
                    Video { anchors.fill: parent; cam: q.cam; visible: q.visible }
                    Toca { id: ta; anchors.fill: parent; mudo: q.mudo; visible: q.frente === ta; onChegou: q.chegou(ta); onFalhou: q.falhou(ta); onAcabou: q.fim(ta) }
                    Toca { id: tb; anchors.fill: parent; mudo: q.mudo; visible: q.frente === tb; onChegou: q.chegou(tb); onFalhou: q.falhou(tb); onAcabou: q.fim(tb) }
                    // o quadrinho em volta do que foi visto, na hora em que o Frigate mediu
                    Rectangle { readonly property var c: q.ev ? q.ev.caixa : []; visible: q.gravado && !q.vem && c.length === 4 && Math.abs(q.hora - q.ev.na) < 1; color: "transparent"; border.width: 3; radius: 4; border.color: q.ev ? T.COR[q.ev.k] : "white"
                        x: visible ? c[0] * im.width - 4 : 0; y: visible ? c[1] * im.height - 4 : 0; width: visible ? c[2] * im.width + 8 : 0; height: visible ? c[3] * im.height + 8 : 0 } }
                function meio() { contentX = Math.max(0, (contentWidth - width) / 2) }
                onWidthChanged: Qt.callLater(meio)
                onContentWidthChanged: Qt.callLater(meio) } }
        // de onde e a imagem
        Rectangle { x: 14; y: q.cheia ? 24 : 14; height: 32; radius: 16; width: mr.width + 24; color: "#D90B1024"
            Row { id: mr; anchors.centerIn: parent; spacing: 8
                Rectangle { visible: !q.gravado; width: 9; height: 9; radius: 5; color: "#FF5A52"; anchors.verticalCenter: parent.verticalCenter }
                Txt { tam: 14; font.weight: Font.DemiBold; text: !q.gravado ? "Ao vivo" : T.hm(q.hora, true) + (q.estado === "abrindo" ? " · abrindo" : "") } } }
        Rectangle { visible: q.gravado && (q.estado === "sem" || q.estado === "erro"); anchors.centerIn: parent; width: ms.width + 40; height: 48; radius: 24; color: "#E60B1024"; Txt { id: ms; anchors.centerIn: parent; text: q.estado === "sem" ? "Não há gravação nesse horário" : "O Frigate não abriu essa gravação" } }
        Row { x: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: q.cheia ? 40 : 14; spacing: 10
            Bot { visible: q.gravado; icone: q.tocando ? "pause" : "play_arrow"; onTocou: q.pausa() }
            Bot { visible: q.gravado; icone: "replay_10"; onTocou: q.anda(-10) }
            Bot { visible: q.gravado; icone: "forward_10"; onTocou: q.anda(10) }
            Bot { visible: !q.gravado; icone: q.mudo ? "volume_off" : "volume_up"; destaque: !q.mudo; onTocou: q.poeSom() }
            Bot { visible: !q.gravado; icone: "photo_camera"; onTocou: gr.foto(q.cam, 0) }
            Bot { visible: !q.gravado && !!q.cap.grava; readonly property bool on: !!gr.gravando[q.cam]; icone: on ? "stop" : "fiber_manual_record"; color: on ? "#D93A34" : "#CC0B1024"; onTocou: gr.grava(q.cam) } }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: q.cheia ? 40 : 14; spacing: 10
            Bot { visible: q.gravado; icone: q.mudo ? "volume_off" : "volume_up"; destaque: !q.mudo; onTocou: q.poeSom() }
            Bot { visible: q.gravado; icone: "photo_camera"; onTocou: gr.foto(q.cam, q.hora) }
            Bot { visible: !q.gravado && !q.cheia; icone: "picture_in_picture_alt"; onTocou: q.pip() }
            Bot { visible: q.cheia; icone: q.inteira ? "zoom_out_map" : "crop_16_9"; onTocou: q.inteira = !q.inteira }
            Bot { icone: q.cheia ? "fullscreen_exit" : "fullscreen"; onTocou: q.cheia = !q.cheia } }
        Setas { visible: !q.gravado && !!q.cap.ptz; cam: q.cam; anchors.right: parent.right; anchors.rightMargin: 14; anchors.bottom: parent.bottom; anchors.bottomMargin: q.cheia ? 98 : 70; tam: Math.min(118, palco.height - 90) }
    }
}
