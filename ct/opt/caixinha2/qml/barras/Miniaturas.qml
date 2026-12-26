import QtQuick
import ".."
import "../abrir"
import "../musica"
// mouse parado num app aberto da barra: a janela dele em miniatura, ao vivo, como no Windows. Clicar traz o app; o X fecha.
// So com mouse: no toque, segurar o icone ja abre o menu
Rectangle { id: mi
    property string ident                  // de quem e o cartao
    property string calado                 // acabou de clicar neste: so volta depois que o mouse sair dele
    readonly property string alvo: aj.v.mini_barra === false ? "" : barra.sobre
    readonly property bool aberta: !!ident
    property var js: []                    // janelas
    function acha(id) { var ids = barra.par[0] === id ? barra.par : [id], l = []; for (var i of ids) if (raiz.aberto(i)) for (var w of raiz.janelasDe(i)) if (w.pronto) l.push(w); return l.slice(0, 4) }
    function mostra(id) { var l = acha(id); if (!l.length) { ident = ""; return } js = l; meio = barra.x + barra.centroX(id); ident = id }
    function fecha() { espera.stop(); ident = "" }
    // a mesma altura para todas, a maior que cabe: num par de tamanhos diferentes nada sobra embaixo da menor
    readonly property real alt: { var s = 0, n = js.length; for (var w of js) if (w && w.miolo.height > 0) s += w.miolo.width / w.miolo.height; return s > 0 ? Math.min(290, ((n > 1 ? 660 : 320) - (n - 1) * 12) / s) : 100 }
    // o som de cada app (som/deapp.py): quem toca musica mostra a capa com os botoes, e a bolinha no logo liga e desliga o som dele
    // pergunta de todos os abertos assim que o mouse chega na barra: a miniatura ja nasce com os botoes e no tamanho certo
    function escuta() { var q = {}; for (var k = 0; k < raiz.janelas.count; k++) { var w = raiz.janelas.get(k); if (raiz.aberto(w.ident)) q[w.ident] = w.interno ? 0 : raiz.pidDe(w.uid) } sap.olha(JSON.stringify(Object.keys(q).map(i => [i, q[i]]))) }
    Timer { interval: 1000; repeat: true; triggeredOnStart: true; running: mi.aberta || !!mi.alvo; onTriggered: mi.escuta() }
    onAlvoChanged: { if (alvo !== calado) calado = ""; if (!alvo) { espera.stop(); if (aberta) some.restart(); return } some.stop(); if (alvo === ident || alvo === calado) return; if (aberta) mostra(alvo); else espera.restart() }
    Timer { id: espera; interval: 380; onTriggered: if (mi.alvo && !raiz.andando && mi.alvo !== mi.calado) mi.mostra(mi.alvo) }
    Timer { id: some; interval: 260; onTriggered: if (!mi.alvo && !hh.hovered) mi.fecha() }
    HoverHandler { id: hh; onHoveredChanged: if (hovered) some.stop(); else if (!mi.alvo) some.restart() }
    Connections { target: raiz; function onVersaoChanged() { mi.calado = mi.alvo; mi.fecha() } }
    Connections { target: arrasto; function onAtivoChanged() { mi.fecha() } }
    Connections { target: menuApp; function onAbertoChanged() { mi.fecha() } }
    property real meio: raiz.width / 2        // so muda ao mostrar: sumindo, ela apaga onde esta
    width: li.width + 24; height: li.height + 22; radius: 20; color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
    x: Math.max(10, Math.min(raiz.width - 10 - width, meio - width / 2)); y: raiz.height - 84 - height + sobe
    property real sobe: aberta ? 0 : 10; Behavior on sobe { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }      // so ao aparecer: trocar de app nao anima tamanho nem lugar
    opacity: aberta ? 1 : 0; visible: opacity > 0 || (arrasto.ativo && arrasto.de === "mini");      // levando um app daqui: some, mas continua com o toque
    Behavior on opacity { NumberAnimation { duration: 130 } }
    Row { id: li; x: 12; y: 10; spacing: 12
        Repeater { model: mi.js.length
            Item { id: q; required property int index; readonly property var w: mi.js[index] || null; readonly property real escala: w ? mi.alt / w.miolo.height : .2
                readonly property var sm: w && sap.e[w.ident] || ({}); readonly property bool toca: !!sm.musica
                width: w ? Math.max(150, w.miolo.width * escala) : 150; height: 38 + mi.alt
                function vai() { var i = w.ident; mi.fecha(); if (raiz.visivel(i)) raiz.mostra(i, "cheia"); else raiz.abre(i, "cheia", 0, 0) }
                MouseArea { id: mq; anchors.fill: parent; hoverEnabled: true; onClicked: q.vai() }
                Bolinha { id: lg; ident: q.w ? q.w.ident : ""; tam: 26; y: 2; opacity: arrasto.ativo && arrasto.de === "mini" && arrasto.ident === ident ? 0 : q.sm.mudo ? .45 : 1; scale: tl.pressed ? .9 : tl.sob ? 1.14 : 1; Behavior on scale { NumberAnimation { duration: 130 } } }
                // segurar (ou puxar) o logo leva so este app, para fora do par
                ToqueApp { id: tl; x: -8; y: -7; width: 44; height: 44; hoverEnabled: true; ident: lg.ident; de: "mini"; circulo: lg; direto: true; onTocou: q.vai() }
                // o som e so a bolinha: o clique e o realce ficam dentro dela
                Rectangle { visible: !!q.sm.som; x: 14; y: 14; width: 20; height: 20; radius: 10; color: q.sm.mudo ? "#D64541" : raiz.realce; border.width: 2; border.color: ml.containsMouse ? "white" : raiz.painel; Icone { anchors.centerIn: parent; text: q.sm.mudo ? "volume_off" : "volume_up"; tam: 12; color: q.sm.mudo ? "white" : raiz.sobreRealce }
                    MouseArea { id: ml; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; onClicked: sap.mudo(q.w.ident, q.w.interno ? 0 : raiz.pidDe(q.w.uid)) } }
                Txt { x: 38; y: 5; width: parent.width - 38 - 32; tam: 14; font.weight: Font.DemiBold; text: { var t = q.w && q.w.topo && q.w.topo.toplevel ? q.w.topo.toplevel.title : ""; return t || (q.w ? raiz.nomeApp(q.w.ident) : "") } }
                Redondo { visible: !!q.w; icone: "close"; tam: 28; anchors.right: parent.right; y: 1; onTocou: { q.w.seco = true; raiz.fecha(q.w.uid); mi.fecha() } }
                Rectangle { anchors.fill: im; anchors.margins: -2; radius: 14; color: "transparent"; border.width: 2; border.color: raiz.realce; visible: mq.containsMouse }
                ImagemApp { id: im; pequena: true; y: 36; anchors.horizontalCenter: parent.horizontalCenter; width: q.w ? q.w.miolo.width * q.escala : 0; height: parent.height - 38; raio: 12; visible: !q.toca; janela: mi.visible && !q.toca ? q.w : null; viva: mi.visible; acorda: mi.visible }
                // tocando musica: a capa do disco no lugar da tela do app, com os botoes nela
                Item { id: cd; visible: q.toca; anchors.fill: im; readonly property bool anda: cx.faixa.titulo === q.sm.titulo && cx.faixa.dur > 0
                    Capa { anchors.fill: parent; raio: 12; url: q.toca && q.sm.capa || "" }
                    Rectangle { anchors.fill: parent; radius: 12; gradient: Gradient { GradientStop { position: .25; color: "#000b0616" } GradientStop { position: .72; color: "#d80b0616" } GradientStop { position: 1; color: "#f20b0616" } } }
                    Column { x: 12; width: parent.width - 24; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; spacing: 2
                        Txt { width: parent.width; tam: 15; font.weight: Font.DemiBold; elide: Text.ElideRight; text: q.sm.titulo || "" }
                        Txt { visible: !!text; width: parent.width; tam: 13; opacity: .75; elide: Text.ElideRight; text: q.sm.artista || "" }
                        Item { width: 1; height: 5 }
                        Rectangle { visible: cd.anda; width: parent.width; height: 3; radius: 2; color: Qt.rgba(1, 1, 1, .22); Rectangle { height: 3; radius: 2; color: raiz.realce; width: cd.anda ? parent.width * Math.min(1, cx.faixa.pos / cx.faixa.dur) : 0 } }
                        Item { width: 1; height: 5 }
                        Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 8
                            Redondo { icone: "skip_previous"; tam: 36; onTocou: sap.faz(q.w.ident, "Previous") }
                            Redondo { icone: q.sm.tocando ? "pause" : "play_arrow"; tam: 36; destaque: true; onTocou: sap.faz(q.w.ident, "PlayPause") }
                            Redondo { icone: "skip_next"; tam: 36; onTocou: sap.faz(q.w.ident, "Next") } } } } } } }
}
