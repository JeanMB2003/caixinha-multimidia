import QtQuick
import "../vivo" as Vv
import ".."
import "../pecas"
import "../barras"
import "../paginas"
import "../avisos"
import "../casa" as Ca
import "../links" as Li
// central de acoes. Um tamanho so: trocar de pagina nunca muda a janela, o que nao cabe rola por dentro
Item { id: c
    readonly property int larg: 470
    readonly property int alt: Math.min(raiz.pe - 8 - (raiz.paisagem ? 8 : 24), 30 + 46 + 12 + 100 + 12 + linhas(aj.v.central.largos, 2) * 72 + 2 + linhas(aj.v.central.redondos, 4) * 94 + 4 + (wd.brilho >= 0 ? 96 : 42) + (aj.v.central.camera ? 184 : 0) + 10)
    function linhas(l, n) { return Math.ceil(l.length / n) }
    property string pag: ""                 // "" = a central
    property bool energia: false
    readonly property string so: raiz.central && !pag && principal.item ? principal.item.so : ""     // dedo na barra: some tudo, fica so ela
    readonly property bool temBarras: !pag
    function vai(p) { pag = p === "bt" ? "wifi" : p === "servidor" ? "monitor" : p; if (p === "bt") aba = 1; else if (p === "wifi") aba = 0; if (p === "links" && !raiz.central) raiz.central = true }
    property int aba: 0
    // app da caixinha aberto pela bandeja: a mesma janela da central, so com ele. Fechar nao volta para a central
    property bool deFora: false
    readonly property var telas: ({ relogio: "../relogio/App.qml", arquivos: "../arquivos/Pagina.qml", lixeira: "../lixeira/Pagina.qml", musicas: "../musica/Pagina.qml", video: "../video/Pagina.qml", fotos: "../fotos/Pagina.qml", monitor: "../monitor/Pagina.qml" })
    readonly property var paginaDe: ({ links: "links", casa: "casa", cameras: "cams", relogio: "relogio", arquivos: "arquivos", lixeira: "lixeira", musicas: "musicas", fotos: "fotos", video: "video", monitor: "monitor" })
    readonly property string appDe: pag === "cams" ? "cameras" : pag
    function abreApp(id) { var p = paginaDe[id]; if (raiz.central && pag === p) { raiz.central = false; return } raiz.central = true; vai(p); deFora = true }
    readonly property var dentro: pag === "casa" ? pl.item : null      // a Casa tem telas de dentro, com voltar
    readonly property var nomes: ({ wifi: "Conexões", som: "Som", tela: "Tela", casa: "Casa", avisos: "Avisos", busca: "Buscar música", editar: "Arrumar a central", links: "Links", cams: "Câmeras", dnd: "Não perturbe" })
    readonly property var ajuste: ({ wifi: aba ? "bluetooth" : "rede", som: "som", tela: "tela", dnd: "dnd" })
    anchors.fill: parent; visible: opacity > 0; opacity: posta ? 1 : 0; enabled: raiz.central; Behavior on opacity { enabled: !c.seco; NumberAnimation { duration: 110 } }
    // trocando com os Ajustes (ajustes/Solto.qml) ela fica inteira por baixo, sem apagar nem andar
    property bool seco: false; property bool posta: false
    function acerta() { var q = raiz.central || ajustesSolto.troca === "ida"; if (q === posta) return; seco = ajustesSolto.troca !== "" || ajustesSolto.aberto; posta = q; seco = false }
    Connections { target: ajustesSolto; function onTrocaChanged() { c.acerta() } }
    onOpacityChanged: if (!opacity) { pag = ""; energia = false; deFora = false }
    Connections { target: raiz; function onCentralChanged() { c.acerta(); if (raiz.central) { raiz.gaveta = false; raiz.mais = false; wd.leBrilho() } } }
    Rectangle { anchors.fill: parent; color: "black"; opacity: c.so ? 0 : .32; Behavior on opacity { NumberAnimation { duration: 160 } } }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: raiz.central = false; onWheel: {} }

    // -- em cima: temporizador e avisos
    Column { id: cima; x: cartao.x; width: c.larg; spacing: 10; y: cartao.y - height - 10 + (fora ? 34 : 0); visible: opacity > 0; opacity: c.so || fora ? 0 : 1; scale: fora ? .95 : 1; transformOrigin: Item.Bottom
        // recolhe para tras do painel quando ele vira os Ajustes ou uma pagina, e sai de la na volta
        readonly property bool fora: !!c.pag || ajustesSolto.aberto || ajustesSolto.troca === "ida"
        Behavior on opacity { NumberAnimation { duration: cima.fora ? 130 : 220 } } Behavior on y { enabled: c.posta && c.opacity === 1; NumberAnimation { duration: cima.fora ? 150 : 260; easing.type: Easing.OutCubic } } Behavior on scale { NumberAnimation { duration: cima.fora ? 150 : 260; easing.type: Easing.OutCubic } }
        Loader { width: c.larg; source: "../relogio/TempoCartao.qml"; active: true }
        Rectangle { visible: aj.v.central.avisos !== false && av.lista.length > 0 && cartao.y > 220; width: c.larg; height: ca.height + 24; radius: 28; color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12); Vv.Vidro { anchors.fill: parent; anchors.margins: 1; raio: 27; cheio: 0 } MouseArea { anchors.fill: parent }
            Column { id: ca; x: 14; y: 12; width: parent.width - 28; spacing: 8
                Item { width: parent.width; height: 40; Txt { x: 4; text: "Avisos"; tam: 16; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } Rectangle { x: 64; width: 24; height: 24; radius: 12; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter; Txt { anchors.centerIn: parent; text: av.lista.length; tam: 13; color: raiz.sobreRealce } }
                    Row { anchors.right: parent.right; spacing: 8; BotaoTexto { height: 40; texto: "Ver todos"; onTocou: c.vai("avisos") } BotaoTexto { height: 40; texto: "Limpar"; onTocou: av.limpa() } } }
                Caixa { Repeater { model: av.lista.slice(0, cartao.y > 330 ? 2 : 1); Linha { required property var modelData; a: modelData; width: c.larg - 56 } } } } } }

    Rectangle { id: cartao; layer.enabled: c.opacity < 1 && c.opacity > 0; layer.smooth: true; layer.textureSize: Qt.size(Math.round(width * 1.5), Math.round(height * 1.5))      // apaga como uma folha so
        visible: !(ajustesSolto.troca && ajustesSolto.meuQuadro); width: c.larg; height: c.alt; x: raiz.width - width - 12; y: raiz.pe - 8 - height + (c.posta ? 0 : 28); Behavior on y { enabled: !c.seco; NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
        radius: 28; color: Qt.alpha(raiz.painel, c.so ? 0 : .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, c.so ? 0 : .12); Behavior on color { ColorAnimation { duration: 140 } }
        Vv.Vidro { anchors.fill: parent; anchors.margins: 1; raio: 27; cheio: 0; opacity: c.so ? 0 : 1; visible: opacity > 0 && c.visible; Behavior on opacity { NumberAnimation { duration: 140 } } }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }
        Loader { id: principal; asynchronous: true; active: true; visible: !c.pag; x: 16 - 26 * (1 - volta) - (ajustesSolto.troca === "volta" ? 26 * (1 - ajustesSolto.la) : 0); opacity: volta * ajustesSolto.la; y: 16; width: parent.width - 32; height: parent.height - 32; sourceComponent: Principal {}
            property real volta: 1; NumberAnimation on volta { id: vem; running: false; from: 0; to: 1; duration: 240; easing.type: Easing.OutCubic } onVisibleChanged: if (visible && c.posta && c.opacity === 1 && !ajustesSolto.troca) vem.restart(); else { vem.stop(); volta = 1 } }
        Item { visible: !!c.pag; opacity: ajustesSolto.la; x: 16; y: 16; width: parent.width - 32; height: 46
            Redondo { icone: c.deFora && !(c.dentro && c.dentro.temVolta) ? "close" : "arrow_back"; tam: 46; onTocou: if (c.dentro && c.dentro.temVolta) c.dentro.volta(); else if (c.deFora) raiz.central = false; else c.pag = "" }
            Txt { x: 60; width: 220; anchors.verticalCenter: parent.verticalCenter; tam: 20; font.weight: Font.DemiBold; text: c.dentro ? c.dentro.titulo : c.pag === "calendario" && pl.item ? pl.item.titulo : c.nomes[c.pag] || raiz.nomeApp(c.pag) }
            Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Redondo { visible: c.pag === "calendario"; icone: "chevron_left"; tam: 44; onTocou: pl.item.anda(-1) } Redondo { visible: c.pag === "calendario"; icone: "chevron_right"; tam: 44; onTocou: pl.item.anda(1) }
                BotaoTexto { visible: !!c.ajuste[c.pag]; height: 44; icone: "tune"; texto: "Mais ajustes"; onTocou: acoes.faz("ajustes", c.ajuste[c.pag]) }
                BotaoTexto { visible: !!c.dentro && c.dentro.editando; height: 44; icone: "check"; texto: "Pronto"; destaque: true; onTocou: c.dentro.edita() }
                Redondo { visible: !!c.dentro && c.dentro.arruma && !c.dentro.editando; icone: "edit"; tam: 44; onTocou: c.dentro.edita() }
                Redondo { visible: !!c.dentro && !!c.dentro.topo; icone: visible ? c.dentro.topo : ""; tam: 44; onTocou: c.dentro.tocaTopo() }
                Redondo { visible: !!c.dentro; icone: "picture_in_picture_alt"; tam: 44; onTocou: { var v = c.dentro.onde || c.dentro.tela; raiz.central = false; acoes.faz("casa_solta", v) } }
                BotaoTexto { visible: c.pag === "links"; height: 44; icone: pl.item && pl.item.editando ? "check" : "dashboard_customize"; texto: pl.item && pl.item.editando ? "Pronto" : "Organizar"; destaque: !!pl.item && !!pl.item.editando; onTocou: pl.item.editando = !pl.item.editando }
                Redondo { visible: c.pag === "relogio"; icone: "bedtime"; tam: 44; onTocou: { raiz.central = false; descansa.abre() } }
                Redondo { visible: c.pag === "links" || c.pag === "cams" || !!c.telas[c.pag]; icone: "open_in_full"; tam: 44; onTocou: { var a = c.appDe; raiz.central = false; raiz.mostra(a, "cheia") } }
                BotaoTexto { visible: c.pag === "editar"; height: 44; icone: "check"; texto: "Concluir"; destaque: true; onTocou: c.pag = "" }
                BotaoTexto { visible: c.pag === "avisos" && av.lista.length > 0; height: 44; icone: "clear_all"; texto: "Limpar tudo"; onTocou: av.limpa() } } }
        Loader { id: pl; x: 16 + 26 * (1 - chega); opacity: chega * ajustesSolto.la; y: 76; property real chega: 1; NumberAnimation on chega { id: chegaA; running: false; from: 0; to: 1; duration: 240; easing.type: Easing.OutCubic } onLoaded: if (c.posta && c.opacity === 1) chegaA.restart(); else { chegaA.stop(); chega = 1 }
             width: parent.width - 32; height: parent.height - 76 - 16; active: !!c.pag
            sourceComponent: ({ wifi: pConex, som: pSom, tela: pTela, casa: pCasa, avisos: pAvisos, busca: pBusca, editar: pEditar, calendario: pCal, links: pLinks, cams: pCams, dnd: pDnd })[c.pag] || (c.telas[c.pag] ? pApp : null) } }

    Component { id: pConex; Item {
        Rectangle { id: ab; width: parent.width; height: 46; radius: 23; color: Qt.rgba(1, 1, 1, .08); Row { x: 4; y: 4; Repeater { model: [["wifi", "Internet"], ["bluetooth", "Bluetooth"]]; Rectangle { id: q; required property var modelData; required property int index; width: (ab.width - 8) / 2; height: 38; radius: 19; color: c.aba === index ? raiz.realce : "transparent"
            Row { anchors.centerIn: parent; spacing: 8; Icone { text: q.modelData[0]; tam: 20; color: ct.color } Txt { id: ct; text: q.modelData[1]; tam: 15; font.weight: Font.DemiBold; color: c.aba === q.index ? raiz.sobreRealce : "white" } } MouseArea { anchors.fill: parent; onClicked: c.aba = q.index } } } } }
        Rola { y: 58; width: parent.width; height: parent.height - 58; Loader { width: parent.width; sourceComponent: c.aba ? cBt : cNet } Component { id: cNet; Internet {} } Component { id: cBt; Bluetooth {} } } } }
    Component { id: pSom; Rola { Volume { width: parent.width; height: 42 } Rotulo { text: "Dispositivo de saída" } SaidaSom {} Rotulo { text: "Dispositivo de entrada" } EntradaSom {} Barrona { visible: som.mic >= 0; width: parent.width; height: 42; icone: "mic"; valor: Math.max(0, som.mic) / 100; onMudou: v => som.poeMic(Math.round(v * 100)) } Kronos1 {} } }
    Component { id: pTela; Rola { Brilho { visible: wd.brilho >= 0; width: parent.width; height: 42 } Caixa {
            Lin { icone: "dark_mode"; cor: "#5A4BC0"; nome: "Modo noturno"; sub: est.c.modo === "auto" ? "Das " + est.c.noite_ini + "h às " + est.c.noite_fim + "h, sozinho" : "Na mão"; Chave { valor: !!cx.cores.noturno; onMudou: v => acoes.faz("noturno", v ? "on" : "off") } }
            Lin { icone: "brightness_low"; cor: "#C2571A"; nome: "Brilho baixo à noite"; sub: "Também vale no descanso"; Chave { valor: !!aj.v.not_brilho; onMudou: v => aj.muda("not_brilho", v) } }
            Lin { icone: "bedtime"; cor: "#3949AB"; nome: "Descanso"; sub: aj.v.d.ativo ? "Depois de " + aj.v.d.minutos + " min parada" : "Só quando pedir"; BotaoTexto { height: 40; texto: "Abrir agora"; onTocou: acoes.faz("descanso") } } }
        Rotulo { text: "Papel de parede"; BotaoTexto { height: 38; texto: "Ver todos"; onTocou: acoes.faz("ajustes", "papel") } } Papeis { width: parent.width; max: 4 } } }
    Component { id: pCasa; Ca.Painel { onSaiu: raiz.central = false } }
    Component { id: pAvisos; Avisos {} } Component { id: pBusca; Busca {} } Component { id: pEditar; Editar {} } Component { id: pCal; Calendario {} } Component { id: pDnd; Dnd {} }
    Component { id: pLinks; Li.Grade { largo: 146; alvo: 104; onAbriu: raiz.central = false; onEdita: d => { raiz.central = false; raiz.mostra("links", "cheia") } } }
    Component { id: pCams; Cameras {} }
    Component { id: pApp; Item { clip: true; Loader { anchors.fill: parent; anchors.leftMargin: -10; anchors.rightMargin: -10; anchors.bottomMargin: -14; source: c.telas[c.pag] || ""; onLoaded: if (item.hasOwnProperty("noFloat")) item.noFloat = true } } }

    // -- botao de desligar
    MouseArea { anchors.fill: parent; visible: c.energia; onClicked: c.energia = false }
    Rectangle { opacity: c.energia ? 1 : 0; visible: opacity > 0; enabled: c.energia; scale: .92 + .08 * opacity; transformOrigin: Item.TopRight; Behavior on opacity { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } } x: cartao.x + c.larg - width - 14; y: cartao.y + 70; width: 300; height: en.height + 16; radius: 22; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .2); Column { id: en; y: 8; width: parent.width
        Repeater { model: [["bedtime", "Descansar agora", "descanso", ""], ["refresh", "Reiniciar a interface", "reinicia_interface", "Os apps abertos fecham."], ["restart_alt", "Reiniciar a caixinha", "reinicia_caixinha", "Demora perto de um minuto para voltar."], ["power_settings_new", "Desligar a caixinha", "desliga_caixinha", "Para ligar de novo vai ser preciso ir no Proxmox."]]
            Rectangle { id: e; required property var modelData; width: en.width; height: 50; color: em.pressed ? Qt.rgba(1, 1, 1, .1) : "transparent"; readonly property color tinta: modelData[2] === "desliga_caixinha" ? "#FF8A80" : "white"; Icone { x: 18; text: e.modelData[0]; tam: 22; color: e.tinta; anchors.verticalCenter: parent.verticalCenter } Txt { x: 54; text: e.modelData[1]; color: e.tinta; font.weight: Font.DemiBold; tam: 15; anchors.verticalCenter: parent.verticalCenter }
                MouseArea { id: em; anchors.fill: parent; onClicked: { c.energia = false; raiz.central = false; var m = e.modelData; if (m[3]) raiz.pergunta(m[1] + "?", m[3], m[1].split(" ")[0], () => acoes.faz(m[2])); else acoes.faz(m[2]) } } } } } } }
