import QtQuick
import ".."
import "../abrir"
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
    // o som de cada app (som/deapp.py): quem toca musica ganha os botoes embaixo, e o logo liga e desliga o som dele
    readonly property int pe: { for (var w of js) if (w && (sap.e[w.ident] || {}).musica) return 52; return 0 }
    // pergunta de todos os abertos assim que o mouse chega na barra: a miniatura ja nasce com os botoes e no tamanho certo
    function escuta() { var q = {}; for (var k = 0; k < raiz.janelas.count; k++) { var w = raiz.janelas.get(k); if (raiz.aberto(w.ident)) q[w.ident] = w.interno ? 0 : raiz.pidDe(w.uid) } sap.olha(JSON.stringify(Object.keys(q).map(i => [i, q[i]]))) }
    Timer { interval: 1000; repeat: true; triggeredOnStart: true; running: mi.aberta || !!mi.alvo; onTriggered: mi.escuta() }
    onAlvoChanged: { if (alvo !== calado) calado = ""; if (!alvo) { espera.stop(); if (aberta) some.restart(); return } some.stop(); if (alvo === ident || alvo === calado) return; if (aberta) mostra(alvo); else espera.restart() }
    Timer { id: espera; interval: 380; onTriggered: if (mi.alvo && mi.alvo !== mi.calado) mi.mostra(mi.alvo) }
    Timer { id: some; interval: 260; onTriggered: if (!mi.alvo && !hh.hovered) mi.fecha() }
    HoverHandler { id: hh; onHoveredChanged: if (hovered) some.stop(); else if (!mi.alvo) some.restart() }
    Connections { target: raiz; function onVersaoChanged() { mi.calado = mi.alvo; mi.fecha() } }
    Connections { target: arrasto; function onAtivoChanged() { mi.fecha() } }
    Connections { target: menuApp; function onAbertoChanged() { mi.fecha() } }
    property real meio: raiz.width / 2        // so muda ao mostrar: sumindo, ela apaga onde esta
    width: li.width + 24; height: li.height + 22; radius: 20; color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
    x: Math.max(10, Math.min(raiz.width - 10 - width, meio - width / 2)); y: raiz.height - 84 - height + sobe
    property real sobe: aberta ? 0 : 10; Behavior on sobe { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }      // so ao aparecer: trocar de app nao anima tamanho nem lugar
    opacity: aberta ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 130 } }
    Row { id: li; x: 12; y: 10; spacing: 12
        Repeater { model: mi.js.length
            Item { id: q; required property int index; readonly property var w: mi.js[index] || null; readonly property real escala: w ? Math.min(290 / w.miolo.height, Math.min(320, (660 - (mi.js.length - 1) * 12) / mi.js.length) / w.miolo.width) : .2
                readonly property var sm: w && sap.e[w.ident] || ({}); readonly property bool toca: !!sm.musica
                width: w ? Math.max(150, w.miolo.width * escala) : 150; height: 38 + (w ? w.miolo.height * escala : 100) + mi.pe;
                MouseArea { id: mq; anchors.fill: parent; hoverEnabled: true; onClicked: { var i = q.w.ident; mi.fecha(); if (raiz.visivel(i)) raiz.mostra(i, "cheia"); else raiz.abre(i, "cheia", 0, 0) } }
                Bolinha { ident: q.w ? q.w.ident : ""; tam: 26; y: 2; opacity: q.sm.mudo ? .45 : 1 }
                Rectangle { visible: !!q.sm.som && ml.containsMouse && ml.mouseX > 18 && ml.mouseY > 18; x: 12; y: 12; width: 24; height: 24; radius: 12; color: "transparent"; border.width: 2; border.color: "white" }      // mouse em cima: contorna so o simbolo do som
                Rectangle { visible: !!q.sm.som; x: 15; y: 15; width: 18; height: 18; radius: 9; color: q.sm.mudo ? "#D64541" : raiz.realce; border.width: 2; border.color: raiz.painel; Icone { anchors.centerIn: parent; text: q.sm.mudo ? "volume_off" : "volume_up"; tam: 11; color: q.sm.mudo ? "white" : raiz.sobreRealce } }
                MouseArea { id: ml; x: -8; y: -8; width: 44; height: 44; enabled: !!q.sm.som; hoverEnabled: true; onClicked: sap.mudo(q.w.ident, q.w.interno ? 0 : raiz.pidDe(q.w.uid)) }
                Txt { x: 38; y: 5; width: parent.width - 38 - 32; tam: 14; font.weight: Font.DemiBold; text: { var t = q.w && q.w.topo && q.w.topo.toplevel ? q.w.topo.toplevel.title : ""; return t || (q.w ? raiz.nomeApp(q.w.ident) : "") } }
                Redondo { visible: !!q.w; icone: "close"; tam: 28; anchors.right: parent.right; y: 1; onTocou: { q.w.seco = true; raiz.fecha(q.w.uid); mi.fecha() } }
                Rectangle { anchors.fill: im; anchors.margins: -2; radius: 14; color: "transparent"; border.width: 2; border.color: raiz.realce; visible: mq.containsMouse }
                ImagemApp { id: im; pequena: true; y: 36; anchors.horizontalCenter: parent.horizontalCenter; width: q.w ? q.w.miolo.width * q.escala : 0; height: parent.height - 38 - mi.pe; raio: 12; janela: mi.visible ? q.w : null; viva: mi.visible; acorda: mi.visible }
                // da largura da miniatura, so os tres botoes
                Item { visible: q.toca; width: im.width; height: 44; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                    Rectangle { anchors.fill: parent; radius: 13; color: Qt.rgba(1, 1, 1, .07) } MouseArea { anchors.fill: parent }
                    Row { anchors.centerIn: parent; spacing: 6
                        Redondo { icone: "skip_previous"; tam: 38; onTocou: sap.faz(q.w.ident, "Previous") }
                        Redondo { icone: q.sm.tocando ? "pause" : "play_arrow"; tam: 38; onTocou: sap.faz(q.w.ident, "PlayPause") }
                        Redondo { icone: "skip_next"; tam: 38; onTocou: sap.faz(q.w.ident, "Next") } } } } } }
}
