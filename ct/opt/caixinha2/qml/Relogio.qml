import QtQuick
import QtQuick.Shapes
// tela cheia: o app completo (relogio/App.qml). Na metade: o card de sempre (hora | carrossel player, cameras, servidor)
Item {
    id: p
    property var jan: null           // a janela dele: decide pelo tamanho para onde vai, nao pelo do meio da animacao
    readonly property bool dividindo: !!jan && raiz.dividida && (raiz.a === jan.uid || raiz.b === jan.uid)   // dividindo e sempre o card, mesmo com muito espaco
    property bool metade: false
    function decide() { if (jan && !jan.naTela) { if (jan.f === 0 && raiz.par.indexOf(jan.uid) < 0 && !raiz.soltas[jan.uid]) metade = false; return } metade = dividindo || (jan ? jan.meta : height) < 900 }
    onDividindoChanged: Qt.callLater(decide)
    onHeightChanged: if (!jan) Qt.callLater(decide)
    onJanChanged: decide()
    Connections { target: p.jan; function onMetaChanged() { Qt.callLater(p.decide) } function onNaTelaChanged() { Qt.callLater(p.decide) } function onFChanged() { if (p.jan.f === 0) Qt.callLater(p.decide) } }
    property bool card: cx.relogio.card
    // trocando de forma a vista, a nova aparece em vez de pular
    property real surge: 1; NumberAnimation { id: anS; target: p; property: "surge"; from: .15; to: 1; duration: 220; easing.type: Easing.OutCubic }
    onMetadeChanged: if (jan && jan.naTela && jan.f === 1) anS.restart(); else { anS.stop(); surge = 1 }
    Loader { anchors.fill: parent; opacity: p.surge; active: !p.metade; source: "relogio/App.qml" }
    component Botoes: Row { spacing: 8
        Redondo { icone: "bedtime"; tam: 44; onTocou: descansa.abre() }
        Redondo { icone: "autorenew"; tam: 44; destaque: cx.relogio.auto; onTocou: { cx.poeRelogio("auto", !cx.relogio.auto); cx.aviso(cx.relogio.auto ? "Troca automática ligada" : "Troca automática desligada") } }
        Redondo { icone: p.card ? "visibility" : "visibility_off"; tam: 44; onTocou: cx.poeRelogio("card", !p.card) } }

    // card escondido: so o relogio
    Item { anchors.fill: parent; opacity: p.surge; visible: p.metade && !p.card
        Botoes { anchors.right: parent.right; anchors.rightMargin: 16; y: 14 }
        Column { anchors.centerIn: parent
            Txt { text: raiz.hora; tam: Math.min(170, p.height * .36); font.weight: Font.ExtraLight; anchors.horizontalCenter: parent.horizontalCenter }
            Txt { text: raiz.dia; tam: 22; font.weight: Font.Light; anchors.horizontalCenter: parent.horizontalCenter } } }

    Cartao { id: cc; opacity: p.surge; visible: p.metade && p.card; radius: 28; width: p.width - 44; height: Math.min(p.height - 28, 500); anchors.centerIn: parent
        property real e: Math.min(1, height / 480)
        Botoes { x: 16; y: 16; scale: cc.e; transformOrigin: Item.TopLeft }
        Column { x: 0; width: cc.width / 2; anchors.verticalCenter: parent.verticalCenter; spacing: 4
            Txt { text: raiz.hora; tam: Math.min(108 * Math.max(.72, cc.e), cc.width * .155); font.weight: Font.ExtraLight; anchors.horizontalCenter: parent.horizontalCenter }
            Txt { text: raiz.dia.replace(", ", ",\n"); tam: 21; font.weight: Font.Light; opacity: .85; horizontalAlignment: Text.AlignHCenter; anchors.horizontalCenter: parent.horizontalCenter } }
        Rectangle { x: cc.width / 2; y: 28; width: 1; height: cc.height - 56; color: Qt.rgba(1, 1, 1, .15) }

        ListView { id: car
            x: cc.width / 2 + 1; width: cc.width / 2 - 1; y: 10; height: cc.height - 40; clip: true
            orientation: ListView.Horizontal; snapMode: ListView.SnapOneItem; highlightRangeMode: ListView.StrictlyEnforceRange; highlightMoveDuration: 320; boundsBehavior: Flickable.DragOverBounds
            cacheBuffer: 0
            model: ["player"].concat(cx.camerasInicio.map(c => "cam:" + c.id), cx.servidorNoInicio ? ["servidor"] : [])
            property double pausa: 0
            function mexeu() { pausa = Date.now() + 20000 }
            onMovementStarted: mexeu()
            delegate: Item { id: pg; required property string modelData; width: car.width; height: car.height
                Item { width: 336; height: 440; anchors.centerIn: parent; scale: Math.min(1, pg.height / 440, pg.width / 340)
                    Loader { anchors.fill: parent; sourceComponent: pg.modelData === "player" ? pgPlayer : pg.modelData === "servidor" ? pgServ : pgCam; onLoaded: if (item.hasOwnProperty("cam")) item.cam = pg.modelData.slice(4) } } } }
        // qualquer toque no carrossel segura a troca por 20 s (sem roubar o toque dos botoes)
        PointHandler { onActiveChanged: if (active) car.mexeu() }
        Timer { interval: 8000; repeat: true; running: cc.visible && cx.relogio.auto && car.count > 1; onTriggered: if (Date.now() >= car.pausa) car.currentIndex = (car.currentIndex + 1) % car.count }
        Row { visible: car.count > 1; spacing: 7; anchors.horizontalCenter: car.horizontalCenter; y: cc.height - 24
            Repeater { model: car.count; Rectangle { required property int index; property bool on: index === car.currentIndex; height: 7; width: on ? 20 : 7; radius: 4; color: on ? raiz.realce : Qt.rgba(1, 1, 1, .35); Behavior on width { NumberAnimation { duration: 180 } } } } }
    }

    Component { id: pgPlayer
        Item { id: pl; property var fx: cx.faixa
            function mmss(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) }
            Rectangle { id: cp; width: 190; height: 190; y: 14; radius: 22; color: Qt.rgba(1, 1, 1, .12); clip: true; anchors.horizontalCenter: parent.horizontalCenter
                Icone { text: "music_note"; tam: 76; anchors.centerIn: parent }
                Image { anchors.fill: parent; source: pl.fx.capa || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(400, 400) } }
            Txt { y: 218; x: 16; width: 304; horizontalAlignment: Text.AlignHCenter; text: pl.fx.titulo || "Nada tocando"; tam: 21; font.weight: Font.DemiBold }
            Txt { y: 248; x: 16; width: 304; horizontalAlignment: Text.AlignHCenter; text: pl.fx.artista || pl.fx.nome || "Na caixinha"; tam: 15; opacity: .75 }
            Row { y: 288; spacing: 14; anchors.horizontalCenter: parent.horizontalCenter
                Redondo { icone: "skip_previous"; tam: 54; anchors.verticalCenter: parent.verticalCenter; onTocou: cx.musica("Previous") }
                Redondo { icone: pl.fx.tocando ? "pause" : "play_arrow"; destaque: true; tam: 68; onTocou: cx.musica("PlayPause") }
                Redondo { icone: "skip_next"; tam: 54; anchors.verticalCenter: parent.verticalCenter; onTocou: cx.musica("Next") } }
            Deslizante { id: ds; visible: (pl.fx.dur || 0) > 0; x: 20; y: 366; width: 296
                property real alvo: -1
                valor: alvo >= 0 ? alvo : pl.fx.dur > 0 ? Math.min(1, pl.fx.pos / pl.fx.dur) : 0
                onMudou: v => alvo = v
                onMexendoChanged: if (!mexendo && alvo >= 0) { cx.vaiPara(alvo * pl.fx.dur); esp.restart() }
                Timer { id: esp; interval: 1200; onTriggered: ds.alvo = -1 } }
            Txt { visible: ds.visible; x: 20; y: 404; tam: 12; opacity: .7; text: pl.mmss(ds.valor * pl.fx.dur) }
            Txt { visible: ds.visible; x: 216; width: 100; horizontalAlignment: Text.AlignRight; y: 404; tam: 12; opacity: .7; text: pl.mmss(pl.fx.dur || 0) } } }

    Component { id: pgCam
        Item { id: cm; property string cam: ""; property var c: cx.cameras.find(x => x.id === cam) || ({})
            Rectangle { x: 14; y: 90; width: 308; height: 174; radius: 16; color: "#101010" }
            Video { x: 14; y: 90; width: 308; height: 174; cam: cm.cam
                Rectangle { x: 10; y: 10; radius: 9; color: "#B0101010"; width: ag.width + 34; height: 26; Rectangle { x: 9; width: 8; height: 8; radius: 4; color: "#FF5A52"; anchors.verticalCenter: parent.verticalCenter } Txt { id: ag; x: 24; tam: 12; font.weight: Font.DemiBold; text: "Agora"; anchors.verticalCenter: parent.verticalCenter } } }
            Txt { y: 282; x: 14; width: 308; horizontalAlignment: Text.AlignHCenter; text: cm.c.nome || ""; tam: 21; font.weight: Font.DemiBold }
            Txt { y: 312; x: 14; width: 308; horizontalAlignment: Text.AlignHCenter; text: "Toque para abrir"; tam: 14; opacity: .75 }
            TapHandler { onTapped: raiz.abre("cameras", "cheia", 0, 0) } } }

    Component { id: pgServ
        Item { id: sv; property var d: cx.servidor
            Timer { interval: 5000; repeat: true; triggeredOnStart: true; running: sv.visible && cc.visible; onTriggered: cx.leServidor() }
            Row { x: 20; y: 12; spacing: 10; Icone { text: "dns"; tam: 26; color: raiz.realce } Txt { text: "Servidor"; tam: 21; font.weight: Font.DemiBold }
                Rectangle { width: 9; height: 9; radius: 5; color: sv.d.ok ? "#4ADE80" : Qt.rgba(1, 1, 1, .35); anchors.verticalCenter: parent.verticalCenter } }
            Txt { x: 20; y: 46; width: 300; tam: 13; opacity: .7; text: sv.d.sub || "conectando ao Proxmox…" }
            Column { x: 14; y: 80; spacing: 10
                Repeater { model: (sv.d.itens || []).length ? 3 : 0
                    Rectangle { id: it; required property int index; property var q: sv.d.itens[index] || ({ n: "", v: 0, a: "", b: "" }); property color cor: ["#6CCBFF", "#C58BFF", "#4ADE80"][index]
                        width: 308; height: 106; radius: 18; color: Qt.rgba(1, 1, 1, .07)
                        property real val: q.v; Behavior on val { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
                        Shape { x: 14; y: 14; width: 78; height: 78; preferredRendererType: Shape.CurveRenderer
                            ShapePath { strokeWidth: 8; strokeColor: Qt.rgba(1, 1, 1, .13); fillColor: "transparent"; PathAngleArc { centerX: 39; centerY: 39; radiusX: 34; radiusY: 34; startAngle: 0; sweepAngle: 360 } }
                            ShapePath { strokeWidth: 8; strokeColor: it.cor; fillColor: "transparent"; capStyle: ShapePath.RoundCap; PathAngleArc { centerX: 39; centerY: 39; radiusX: 34; radiusY: 34; startAngle: -90; sweepAngle: Math.max(1, it.val * 3.6) } }
                            Txt { anchors.centerIn: parent; text: Math.round(it.q.v) + "%"; tam: 18; font.weight: Font.DemiBold } }
                        Column { x: 110; width: 186; anchors.verticalCenter: parent.verticalCenter
                            Txt { text: it.q.n; tam: 17; font.weight: Font.DemiBold }
                            Txt { visible: text !== ""; width: 186; text: it.q.a; tam: 14; opacity: .75 }
                            Txt { visible: text !== ""; width: 186; text: it.q.b; tam: 14; opacity: .75 } } } } }
            TapHandler { onTapped: cx.aviso("O app Sistema ainda não veio para a 2.0") } } }
}
