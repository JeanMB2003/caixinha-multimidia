import QtQuick
// menu de um app (segurar ou botao direito), o mesmo na barra, na gaveta, no "+N" e no inicio
Item {
    id: m
    property bool aberto: false
    property string ident
    property string de
    property string quem             // app do menu (o menu da tela inicial nao usa "ident")
    property real xc; property real y0; property real y1   // centro, topo e base do icone
    property var linhas: []                                // [icone, texto, acao, dica, acao ao segurar]; null = risco
    anchors.fill: parent
    visible: opacity > 0; opacity: aberto ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 130 } }

    function abre(i, d, x, topo, base) {
        if (i.startsWith("pasta:")) { gavetaItem.abrePasta(i.slice(6)); return }
        ident = i; quem = i; de = d; xc = x; y0 = topo; y1 = base
        linhas = monta(i, d); aberto = true
    }
    // linhas prontas (widgets da tela inicial)
    function abreCom(l, x, topo, base, app) { ident = ""; quem = app || ""; de = "inicio"; xc = x; y0 = topo; y1 = base; linhas = l; aberto = true }
    function monta(i, d) {
        var l = [], viva = raiz.acha(i) >= 0 && raiz.casa.aberto(i)
        if (i === "cameras" && cx.cameras.length) {
            cx.cameras.slice(0, 5).forEach((c, k) => l.push(["videocam", c.nome, () => { raiz.camera = k; raiz.mostra(i, "cheia") }]))
            l.push(null)
        }
        if (i === "lixeira" && arq.lixo) l.push(["delete_forever", "Esvaziar", () => raiz.esvaziaLixo()], null)
        if (!raiz.podeAqui(i)) l.push(["picture_in_picture", "Abrir no " + raiz.casa.mons[0].nome, () => raiz.mostra(i, "cheia")])
        else l.push(["fullscreen", "Tela cheia", () => raiz.traz1(i, "cheia")],
               ["picture_in_picture", "Soltar em janela", () => raiz.traz1(i, "janela")],
               [raiz.paisagem ? "align_horizontal_left" : "vertical_align_top", raiz.nomeMetade("cima"), () => raiz.traz1(i, "cima")],
               [raiz.paisagem ? "align_horizontal_right" : "vertical_align_bottom", raiz.nomeMetade("baixo"), () => raiz.traz1(i, "baixo")])
        l.push(null)
        // um item por monitor da lista, menos aquele onde o app ja esta
        if (raiz.podeLa(i)) for (let m1 of raiz.mons) { if (viva ? raiz.casa.donoDe(raiz.uidDe(i)) === raiz.casa.telas[m1.n] : m1.n === raiz.num) continue
            l.push([m1.w > m1.h ? "desktop_windows" : "phone_iphone", (viva ? m1.n === raiz.num ? "Trazer para o " : "Mandar para o " : "Abrir no ") + m1.nome, () => raiz.casa.mandaPara(i, m1.n)]) }
        if (!viva && d !== "barra" && cx.temJanela(i)) l.push(["minimize", "Abrir minimizado", () => raiz.abreMinimizado(i)])
        if (d === "pasta") { var k = gavetaItem.pasta; l.push(["drive_file_move_rtl", "Tirar da pasta", () => gavetaItem.tiraDaPasta(k, i)]) }
        if (l[l.length - 1]) l.push(null)
        l.push(barra.fixos.indexOf(i) >= 0 ? ["push_pin", "Desafixar da barra", () => barra.fixa(i, false)] : ["push_pin", "Fixar na barra", () => barra.fixa(i, true)])
        if (d !== "inicio") l.push(["add_to_home_screen", "Adicionar ao início", () => inicioItem.adiciona("app", { app: i })])
        if (inicioItem.appsPagina.indexOf(i) >= 0) l.push(inicioItem.paginaDoApp(i) < 0 ? ["view_carousel", "Usar como página", () => { raiz.vaiInicio(); inicioItem.usaComoPagina(i) }] : ["view_carousel", "Ir para a página", () => { raiz.vaiInicio(); inicioItem.vaiPagina(inicioItem.paginaDoApp(i)) }])
        l.push(["info", "Informações do app", () => raiz.segundo ? raiz.infoDe(i) : acoes.faz("app_info", i)])
        if (raiz.doSistema(i) && raiz.aberto(i)) l.push(["close", barra.fixos.indexOf(i) >= 0 ? "Recolher" : "Tirar da barra", () => raiz.fecha(raiz.uidDe(i))])
        if (viva && !raiz.doSistema(i)) l.push(["close", "Fechar", () => raiz.fecha(raiz.uidDe(i)), "segure: forçar", () => raiz.forcaFechar(i)])
        return l
    }
    function vai(f) { var d = ident ? y1 - y0 : 86; if (quem) abertura.nasceu(quem, de, { x: xc - d / 2, y: y0 + (ident ? 0 : 6), w: d, h: d }); aberto = false; Qt.callLater(f) }

    MouseArea { anchors.fill: parent; enabled: m.aberto; acceptedButtons: Qt.AllButtons; onPressed: m.aberto = false; onWheel: m.aberto = false }
    Rectangle {
        id: caixa
        readonly property bool junto: m.de === "gaveta" || m.de === "pasta" || m.de === "inicio"   // abre embaixo do app; senao, em cima
        width: 280; height: col.height + 16; radius: 22; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        x: Math.max(12, Math.min(raiz.width - width - 12, m.xc - width / 2))
        y: junto && m.y1 + 30 + height < raiz.height - 90 ? m.y1 + 30 : m.ident === "" && m.y0 - height < 16 ? Math.max(8, Math.min(raiz.height - 90 - height, (m.y0 + m.y1 - height) / 2)) : Math.max(8, m.y0 - height - (junto ? 8 : 18))
        transformOrigin: y > m.y0 ? Item.Top : Item.Bottom
        scale: m.aberto ? 1 : .94; Behavior on scale { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        Column {
            id: col; y: 8; width: parent.width
            // mini player, no menu do app que esta tocando
            Item {
                readonly property string quem: cx.faixa.nome || ""
                visible: !!cx.faixa.titulo && ((m.ident === "ytmusic" && /youtube/i.test(quem)) || (m.ident === "radio" && /shortwave|r.dio/i.test(quem)))
                width: parent.width; height: 58
                Column {
                    x: 18; width: 116; anchors.verticalCenter: parent.verticalCenter
                    Txt { text: cx.faixa.titulo || ""; tam: 15; font.weight: Font.DemiBold; width: parent.width }
                    Txt { text: cx.faixa.artista || ""; tam: 12; opacity: .65; width: parent.width }
                }
                Row {
                    anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 4
                    Redondo { icone: "skip_previous"; tam: 38; onTocou: cx.musica("Previous") }
                    Redondo { icone: cx.faixa.tocando ? "pause" : "play_arrow"; tam: 38; onTocou: cx.musica("PlayPause") }
                    Redondo { icone: "skip_next"; tam: 38; onTocou: cx.musica("Next") }
                }
            }
            Repeater {
                model: m.linhas
                Item {
                    id: li
                    required property var modelData
                    width: col.width; height: modelData ? 44 : 9
                    Rectangle { visible: !li.modelData; width: parent.width; height: 1; y: 4; color: Qt.rgba(1, 1, 1, .10) }
                    Rectangle { visible: !!li.modelData && tm.pressed; anchors.fill: parent; color: Qt.rgba(1, 1, 1, .12) }
                    Icone { visible: !!li.modelData; text: li.modelData ? li.modelData[0] : ""; tam: 21; x: 18; anchors.verticalCenter: parent.verticalCenter }
                    Txt { text: li.modelData ? li.modelData[1] : ""; tam: 15; x: 56; width: parent.width - 66 - (dica.visible ? dica.width + 8 : 0); anchors.verticalCenter: parent.verticalCenter }
                    Txt { id: dica; visible: !!(li.modelData && li.modelData[3]); text: li.modelData && li.modelData[3] || ""; tam: 12; opacity: .5; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter }
                    MouseArea { id: tm; anchors.fill: parent; pressAndHoldInterval: 450; enabled: !!li.modelData && m.aberto; onClicked: m.vai(li.modelData[2]); onPressAndHold: if (li.modelData[4]) m.vai(li.modelData[4]) }
                }
            }
        }
    }
}
