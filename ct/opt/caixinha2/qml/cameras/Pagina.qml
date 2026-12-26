import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// Cameras: ao vivo, historico (gravacao do Frigate) e explorar. Serve em tela cheia, metade e janela
Item { id: p
    readonly property int sel: Math.min(raiz.camera, Math.max(0, cx.cameras.length - 1))
    readonly property string cam: (cx.cameras[sel] || {}).id || ""
    readonly property string nomeCam: (cx.cameras[sel] || {}).nome || ""
    readonly property var cap: gr.cap[cam] || ({})
    property bool noInicio: false    // pagina da tela inicial: pedidos de fora vao para o app
    property string modo: "vivo"
    property real d0: T.zera(T.agora())
    property var tudo: []
    property var horas: []
    property bool lendo: true
    property string so: ""           // tipo escolhido: so ele aparece; vazio = todos
    readonly property var fora: { var f = {}; if (so) for (var t of T.T) if (t[0] !== so) f[t[0]] = true; return f }
    property var aberto: null
    property string painel: ""       // "", ir, exporta
    readonly property var evs: tudo.filter(e => !fora[e.k])
    readonly property real horaVista: quadro.hora
    readonly property bool estreita: width < 560
    readonly property real mg: estreita ? 14 : 20
    function conta(k) { var n = 0; for (var e of tudo) if (e.k === k) n++; return n }
    function liga(k) { so = so === k ? "" : k }
    function le() { lendo = true; gr.dia(cam, d0) }
    onCamChanged: { vivo(); tudo = []; horas = []; if (cam) le() }
    onD0Changed: { tudo = []; horas = []; le() }
    Component.onCompleted: if (cam) le()
    onVisibleChanged: if (visible) { if (modo === "vivo") { if (d0 !== T.zera(T.agora())) d0 = T.zera(T.agora()); else le() } }
    Connections { target: gr
        function onDiaChegou(c, de, j) { if (c !== p.cam || de !== p.d0) return; p.lendo = false; if (!j) { denovo.restart(); return } var r = JSON.parse(j); if (JSON.stringify(r.ev) !== JSON.stringify(p.tudo)) p.tudo = r.ev; p.horas = r.horas; if (p.quer) { var q = p.quer; p.quer = ""; p.evento(q) } }
        function onNovidade(c) { if (c === p.cam && p.visible && p.d0 === T.zera(T.agora())) dnv.restart() }
    }
    Connections { target: gr; enabled: !p.noInicio
        function onPede(n, v) { if (n === "hora") { raiz.abreCamera(p.cam); var h = v.split(":"); p.vai(p.d0 + h[0] * 3600 + h[1] * 60) } else if (n === "evento") { raiz.abreCamera(p.cam); p.evento(v) } } }
    Timer { id: dnv; interval: 1500; onTriggered: p.le() }
    Timer { id: denovo; interval: 6000; onTriggered: if (p.cam && !p.tudo.length) p.le() }      // o Frigate ainda nao respondia
    property string quer: ""
    function evento(v) { if (!evs.length) { if (lendo) quer = v; return } var k = aberto ? evs.findIndex(e => e.id === aberto.id) : -1; pula(v === "ultimo" || k < 0 ? evs[0] : evs[Math.max(0, Math.min(evs.length - 1, k + (v === "anterior" ? 1 : -1)))]) }
    function vivo() { aberto = null; quadro.momento = 0; quadro.ev = null; modo = "vivo"; painel = ""; var h = T.zera(T.agora()); if (d0 !== h) d0 = h }
    function pula(e) {
        if (!e) return; if (!e.clipe) return cx.aviso("Esse evento não tem gravação")
        if (e.cam !== cam) { var i = cx.cameras.findIndex(c => c.id === e.cam); if (i < 0) return; raiz.camera = i }
        var h = T.zera(e.t); if (h !== d0) d0 = h
        aberto = e; modo = "hist"; quadro.toca(e.t, e); fita.mostra(e.t); painel = "" }
    function vai(t) { var l = T.agora() - 20; if (t > l + 60) return cx.aviso("Esse horário ainda não chegou"); aberto = null; modo = "hist"; t = Math.min(t, l); var h = T.zera(t); if (h !== d0) d0 = h; quadro.toca(t, null); fita.mostra(t) }
    function vaiCerto(t) { aberto = null; modo = "hist"; var h = T.zera(t); if (h !== d0) d0 = h; quadro.toca(t, null); fita.mostra(t) }     // sem a folga de 20 s
    function vaiDia(n) { var x = T.somaDias(d0, n); if (x > T.agora()) return; vai(x + (quadro.hora ? quadro.hora - d0 : 43200)) }
    function troca(m) { if (m === modo) return; if (m === "vivo") vivo(); else if (m === "hist") { modo = m; if (!quadro.gravado) vai(T.agora() - 600) } else { if (quadro.gravado) vivo(); modo = m } }

    component Tipo: Rectangle { id: tp; property var t; property int n: -1; readonly property bool on: !p.fora[t[0]]
        width: rt.width + 28; height: 42; radius: 21; color: Qt.rgba(1, 1, 1, mt.pressed ? .24 : .14); opacity: on ? 1 : .42; border.width: p.so === t[0] ? 2 : 0; border.color: t[3]
        Row { id: rt; anchors.centerIn: parent; spacing: 7; Icone { text: tp.t[1]; tam: 21; color: tp.t[3]; anchors.verticalCenter: parent.verticalCenter } Txt { tam: 14; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter; text: tp.t[2] + (tp.n >= 0 ? " " + tp.n : "") } }
        MouseArea { id: mt; anchors.fill: parent; onClicked: p.liga(tp.t[0]) } }
    component Pil: Rectangle { id: pl; property string texto; property string icone; property bool on: false; signal tocou()
        width: rp.width + 30; height: 42; radius: 21; color: on ? raiz.realce : Qt.rgba(1, 1, 1, mp.pressed ? .24 : .12)
        Row { id: rp; anchors.centerIn: parent; spacing: 7; Icone { visible: !!pl.icone; text: pl.icone; tam: 20; color: pl.on ? raiz.sobreRealce : "white"; anchors.verticalCenter: parent.verticalCenter } Txt { text: pl.texto; tam: 14; font.weight: Font.DemiBold; color: pl.on ? raiz.sobreRealce : "white"; anchors.verticalCenter: parent.verticalCenter } }
        MouseArea { id: mp; anchors.fill: parent; onClicked: pl.tocou() } }

    // cabeca
    Item { id: cab; x: p.mg; y: 18; width: p.width - 2 * p.mg; height: p.width < 460 ? 96 : 54
        Column { Txt { text: "Câmeras"; tam: 27; font.weight: Font.DemiBold } Txt { tam: 13; opacity: .75; text: p.modo === "exp" ? "Tudo o que as câmeras viram" : !p.nomeCam ? "Nenhuma câmera" : p.nomeCam + (p.aberto ? ", evento" : quadro.gravado ? ", gravação" : ", ao vivo") } }
        Row { anchors.right: p.width < 460 ? undefined : parent.right; anchors.bottom: parent.bottom; spacing: 8; Repeater { model: [["vivo", "Ao vivo"], ["hist", "Histórico"], ["exp", "Explorar"]]; Pil { required property var modelData; texto: modelData[1]; on: p.modo === modelData[0]; onTocou: p.troca(modelData[0]) } } } }

    Flickable { id: rola; visible: p.modo !== "exp"; y: cab.y + cab.height + 14; width: p.width; height: p.height - y; clip: true; contentHeight: Math.max(col.height + 16, height); interactive: contentHeight > height + 1; boundsBehavior: Flickable.StopAtBounds
        Column { id: col; x: p.mg; width: p.width - 2 * p.mg; spacing: 14
            // a imagem cabe na janela, com os botoes a vista: em janela larga ela fica no meio
            Quadro { id: quadro; anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(parent.width, Math.max(320, (rola.height - 12) * 16 / 9)); height: width * 9 / 16; cam: p.cam; onAcabou: ate => p.vai(ate); onPip: raiz.soltaPip(p.cam); Momento { pag: p; qd: quadro; z: 5 } }
            // o que esta aberto
            Rectangle { visible: !!p.aberto; width: parent.width; height: 60; radius: 18; color: Qt.alpha(raiz.painel, .95); clip: true; readonly property var e: p.aberto || ({ k: "outro", t: 0, f: 1 })
                Rectangle { width: 6; height: parent.height; color: T.COR[parent.e.k] }
                Icone { x: 20; text: parent.e.icone || ""; tam: 30; color: T.COR[parent.e.k]; anchors.verticalCenter: parent.verticalCenter }
                Column { x: 62; width: parent.width - 62 - bf.width - 20; anchors.verticalCenter: parent.verticalCenter
                    Txt { width: parent.width; font.weight: Font.DemiBold; text: p.aberto ? p.aberto.nome + ", " + T.hm(p.aberto.t, true) : "" }
                    Txt { width: parent.width; tam: 13; opacity: .8; text: p.aberto ? T.dura(p.aberto) + (p.aberto.zona ? " · " + p.aberto.zona : "") + " · " + p.aberto.certeza + "% de certeza" : "" } }
                Row { id: bf; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 8; readonly property int k: p.aberto ? p.evs.findIndex(e => e.id === p.aberto.id) : -1
                    Redondo { icone: "skip_previous"; tam: 42; enabled: bf.k >= 0 && bf.k < p.evs.length - 1; opacity: enabled ? 1 : .35; onTocou: p.evento("anterior") }
                    Redondo { icone: "skip_next"; tam: 42; enabled: bf.k > 0; opacity: enabled ? 1 : .35; onTocou: p.evento("proximo") }
                    Pil { texto: "Ao vivo"; onTocou: p.vivo() } } }
            Row { visible: cx.cameras.length > 1; width: parent.width; spacing: 10
                Repeater { model: cx.cameras; Rectangle { id: bc; required property int index; required property var modelData; readonly property bool on: p.sel === index; width: (col.width - 10 * (cx.cameras.length - 1)) / cx.cameras.length; height: 44; radius: 22; color: on ? raiz.realce : Qt.rgba(1, 1, 1, .12)
                    Txt { anchors.centerIn: parent; text: bc.modelData.nome; tam: 15; font.weight: Font.DemiBold; color: bc.on ? raiz.sobreRealce : "white" } MouseArea { anchors.fill: parent; onClicked: raiz.camera = bc.index } } } }
            // linha do tempo
            Rectangle { visible: !!p.cap.grava || p.tudo.length > 0; z: 3; width: parent.width; height: cl.height + 28; radius: 22; color: Qt.rgba(1, 1, 1, .08)
                Column { id: cl; x: 16; y: 14; width: parent.width - 32; spacing: 12
                    Flow { width: parent.width; spacing: 8
                        Row { spacing: 4; width: p.estreita ? cl.width : Math.max(implicitWidth, cl.width - zs.width - 8); Redondo { icone: "chevron_left"; tam: 42; onTocou: p.vaiDia(-1) } Txt { height: 42; verticalAlignment: Text.AlignVCenter; text: T.dia(p.d0); tam: 17; font.weight: Font.DemiBold; leftPadding: 6; rightPadding: 6 } Redondo { icone: "chevron_right"; tam: 42; enabled: p.d0 < T.zera(raiz.agora.getTime() / 1000); opacity: enabled ? 1 : .35; onTocou: p.vaiDia(1) } }
                        Row { id: zs; spacing: 6; Repeater { model: [[86400, "24 h"], [21600, "6 h"], [3600, "1 h"], [600, "10 min"]]; Pil { required property var modelData; texto: modelData[1]; on: Math.abs(fita.n - modelData[0]) < 2; onTocou: fita.amplia(modelData[0]) } }
                            Redondo { icone: "remove"; tam: 42; enabled: fita.n < T.DIA; opacity: enabled ? 1 : .35; onTocou: fita.passoZoom(2) } Redondo { icone: "add"; tam: 42; enabled: fita.n > 300; opacity: enabled ? 1 : .35; onTocou: fita.passoZoom(.5) } } }
                    Fita { id: fita; width: parent.width; d0: p.d0; evs: p.evs; horas: p.horas; aberto: p.aberto; hora: quadro.hora; onAbre: e => p.pula(e); onVai: t => p.vai(t); onD0Changed: if (n >= T.DIA) ini = 0 }
                    Flow { width: parent.width; spacing: 8; Repeater { model: T.T; Tipo { required property var modelData; t: modelData; n: p.conta(modelData[0]) } } }
                    Flow { width: parent.width; spacing: 8; Pil { icone: "schedule"; texto: "Ir para um horário"; on: p.painel === "ir"; onTocou: p.painel = p.painel === "ir" ? "" : "ir" }
                        Pil { visible: !!p.cap.grava; icone: "file_download"; texto: p.aberto ? "Salvar este evento" : "Exportar trecho"; on: p.painel === "exporta"; onTocou: if (p.aberto) gr.trecho(p.cam, p.aberto.t - 5, (p.aberto.f || T.agora() - 20) + 5); else p.painel = p.painel === "exporta" ? "" : "exporta" } }
                    Loader { width: parent.width; active: !!p.painel; visible: active; source: p.painel === "ir" ? "IrPara.qml" : p.painel ? "Exportar.qml" : ""; onLoaded: item.pag = p } } }
            // eventos do dia
            Rectangle { id: ce; width: parent.width; height: Math.max(230, rola.height - y - 16); radius: 22; color: Qt.rgba(1, 1, 1, .08)
                Row { x: 16; y: 14; height: 24; spacing: 8; Txt { text: "Eventos"; tam: 17; font.weight: Font.DemiBold } Txt { visible: p.evs.length > 0; text: { const dia = p.d0 === T.zera(T.agora()) ? " hoje" : " nesse dia"; return p.evs.length + dia } tam: 13; opacity: .75; anchors.verticalCenter: parent.verticalCenter } }
                ListView { id: lv; x: 10; y: 46; width: parent.width - 20; height: parent.height - 56; clip: true; model: p.evs; spacing: 2; boundsBehavior: Flickable.StopAtBounds; reuseItems: true
                    delegate: Rectangle { id: li; required property var modelData; width: lv.width; height: 66; radius: 14; color: p.aberto && p.aberto.id === modelData.id ? Qt.rgba(1, 1, 1, .18) : ml.pressed ? Qt.rgba(1, 1, 1, .1) : "transparent"
                        Mini { x: 6; y: 6; width: 96; height: 54; e: li.modelData } Icone { x: 116; text: li.modelData.icone; tam: 20; color: T.COR[li.modelData.k]; y: 11 } Txt { x: 144; y: 10; width: parent.width - 190; text: li.modelData.nome; font.weight: Font.DemiBold }
                        Txt { x: 116; y: 35; tam: 13; opacity: .8; text: T.hm(li.modelData.t) + " · " + T.dura(li.modelData) } Icone { visible: li.modelData.clipe; text: "play_arrow"; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; opacity: .7 }
                        MouseArea { id: ml; anchors.fill: parent; onClicked: p.pula(li.modelData) } } }
                Txt { visible: !p.evs.length; x: 16; y: 52; width: parent.width - 32; wrapMode: Text.Wrap; opacity: .8; tam: 15; text: p.lendo && !p.tudo.length ? "Buscando…" : p.tudo.length ? "Nada desse tipo nesse dia. Toque nele de novo para ver tudo." : p.cap.detecta === false ? "Esta câmera não detecta nada, só mostra a imagem." : "Nada visto nesse dia." }
                BotaoTexto { visible: !p.evs.length && !p.tudo.length && !p.lendo && !!p.cap.detecta; x: 16; y: 90; height: 42; texto: "Ver o dia anterior"; onTocou: p.d0 = T.somaDias(p.d0, -1) } } } }
    Loader { active: p.modo === "exp"; visible: active; x: p.mg; y: cab.y + cab.height + 14; width: p.width - 2 * p.mg; height: p.height - y; sourceComponent: Explorar { pag: p } }
}
