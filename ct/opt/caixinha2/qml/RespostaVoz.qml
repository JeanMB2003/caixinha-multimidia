import QtQuick
// em cima da faixa da voz: a previsao do tempo, as paginas da pesquisa, a espera ou por que nao deu. Os dados vem do Quiron (/opt/quiron, "cartao")
Item { id: e; readonly property var d: kronos.cartao; readonly property string tipo: kronos.procura ? "espera" : kronos.responde ? d.tipo || "" : ""
    property string mostra; property var c: ({}); onTipoChanged: troca(); onDChanged: troca(); Component.onCompleted: troca()
    function troca() { if (tipo) { c = d; mostra = tipo; aberta = -1; todas = false } }      // ao fechar, o desenho fica ate sumir
    property int aberta: -1; property bool todas: false
    readonly property bool on: kronos.aberto && !!tipo; opacity: on ? kronos.opacity : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 260 } }
    readonly property var icones: ({ sol: "wb_sunny", nuvem: "cloud", chuva: "\u{F0597}", raio: "\u{F067E}", neve: "ac_unit" })
    readonly property var tintas: ["#3b86dc", "#149a72", "#c98a0c", "#c2527a", "#8a5bd6", "#5F6B8A"]
    readonly property color claro: Qt.rgba(1, 1, 1, .08); readonly property color realce: raiz.realce
    Rectangle { anchors.fill: parent; color: "black"; opacity: .3 }
    MouseArea { anchors.fill: parent; onWheel: {} onClicked: if (kronos.v.estado === "parado") kronos.fecha() }      // ja acabou de falar: tocar fora fecha
    component Ico: Icone { property string de; text: e.icones[de] || "cloud"; color: de === "sol" ? "#FFD479" : "white" }
    component Placa: Rectangle { radius: 28; color: Qt.alpha(raiz.painel, 1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14); MouseArea { anchors.fill: parent; onClicked: kronos.lendo() } }

    Item { id: ar; x: 22; y: 22; width: parent.width - 44; height: parent.height - kronos.height - 80
        Loader { id: lo; active: e.visible && !!e.mostra; width: Math.min(700, parent.width); transformOrigin: Item.Bottom; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - height; scale: Math.min(1, ar.height / Math.max(1, height))
            sourceComponent: ({ semana: semana, dia: umDia, fontes: fontes, espera: espera, sem: sem })[e.mostra] || null } }

    Component { id: semana; Placa { height: cs.height + 44; readonly property var a: e.c.agora || ({}); readonly property var dias: e.c.dias || []; readonly property real frio: Math.min(...dias.map(x => x.min)); readonly property real faixa: Math.max(1, Math.max(...dias.map(x => x.max)) - frio); id: s
        Column { id: cs; x: 22; y: 22; width: parent.width - 44
            Item { width: parent.width; height: 196
                Row { x: 10; spacing: 6; Icone { text: "place"; tam: 18; opacity: .8 } Txt { tam: 16; opacity: .8; text: (e.c.cidade || "") + ", agora" } }
                Text { x: 8; y: 20; text: s.a.graus + "°"; color: "white"; font.family: "Noto Sans"; font.weight: Font.ExtraLight; font.pixelSize: 104 }
                Txt { x: 10; y: 154; tam: 18; width: parent.width - 170; text: s.dias.length ? s.a.ceu + " · mínima " + s.dias[0].min + "°, máxima " + s.dias[0].max + "°" : "" }
                Ico { de: s.a.desenho || ""; tam: 132; anchors.right: parent.right; anchors.rightMargin: 10; y: 14 } }
            Repeater { model: s.dias
                Rectangle { id: li; required property var modelData; required property int index; readonly property bool on: kronos.dia === index; readonly property color t: on ? raiz.sobreRealce : "white"
                    width: cs.width; height: 58; radius: 18; color: on ? raiz.realce : "transparent"; Behavior on color { ColorAnimation { duration: 250 } }
                    Rectangle { visible: li.index > 0 && !li.on; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .07) }
                    Txt { x: 12; width: 100; anchors.verticalCenter: parent.verticalCenter; tam: 18; font.weight: Font.DemiBold; color: li.t; text: li.modelData.nome }
                    Ico { x: 122; de: li.modelData.desenho; tam: 27; anchors.verticalCenter: parent.verticalCenter; Binding on color { when: li.on; value: li.t } }
                    Row { visible: li.modelData.chuva !== null && li.modelData.chuva !== undefined; x: 168; spacing: 5; opacity: .85; anchors.verticalCenter: parent.verticalCenter; Icone { text: "beach_access"; tam: 17; color: li.t; anchors.verticalCenter: parent.verticalCenter } Txt { tam: 15; color: li.t; text: li.modelData.chuva + "%" } }
                    Txt { x: 246; width: 44; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter; tam: 18; opacity: .8; color: li.t; text: li.modelData.min + "°" }
                    Rectangle { x: 304; width: parent.width - x - 72; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: li.on ? Qt.alpha(li.t, .2) : Qt.rgba(1, 1, 1, .12)
                        Rectangle { x: (li.modelData.min - s.frio) / s.faixa * parent.width; width: Math.max(8, (li.modelData.max - li.modelData.min) / s.faixa * parent.width); height: 8; radius: 4
                            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: li.on ? li.t : "#8fc7ff" } GradientStop { position: 1; color: li.on ? li.t : "#FFD479" } } } }
                    Txt { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; tam: 18; font.weight: Font.DemiBold; color: li.t; text: li.modelData.max + "°" } } } } } }

    Component { id: umDia; Placa { id: u; height: cd.height + 74; readonly property var x0: (e.c.dias || [])[e.c.dia || 0] || ({})
        Column { id: cd; x: 24; y: 44; width: parent.width - 48; spacing: 12
            Row { spacing: 6; anchors.horizontalCenter: parent.horizontalCenter; opacity: .85; Icone { text: "place"; tam: 18 } Txt { tam: 16; text: (e.c.cidade || "") + ", " + ((u.x0.nome || "").toLowerCase()) + (/^(Se|Te|Qu)/.test(u.x0.nome || "") ? "-feira" : "") } }
            Ico { de: u.x0.desenho || ""; tam: 170; anchors.horizontalCenter: parent.horizontalCenter }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: u.x0.max + "°"; color: "white"; font.family: "Noto Sans"; font.weight: Font.ExtraLight; font.pixelSize: 112; height: 124; verticalAlignment: Text.AlignVCenter }
            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 24; font.weight: Font.DemiBold; text: u.x0.ceu || "" }
            Row { id: tri; width: parent.width; topPadding: 14; spacing: 10; readonly property var l: [[u.x0.min + "°", "Mínima"], [u.x0.max + "°", "Máxima"]].concat(u.x0.chuva === null || u.x0.chuva === undefined ? [] : [[u.x0.chuva + "%", "Chance de chuva"]])
                Repeater { model: tri.l; Rectangle { required property var modelData; width: (tri.width - 10 * (tri.l.length - 1)) / tri.l.length; height: 90; radius: 20; color: e.claro
                    Column { anchors.centerIn: parent; Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 26; font.weight: Font.DemiBold; text: modelData[0] } Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 14; opacity: .8; text: modelData[1] } } } } } } } }

    component Pagina: Rectangle { id: pg; property var f: ({}); property int n: 0; property bool inteira: false; radius: 20; color: mp.pressed ? Qt.rgba(1, 1, 1, .16) : e.claro; height: inteira ? cp.height + 32 : 210; clip: true
        MouseArea { id: mp; anchors.fill: parent; enabled: !pg.inteira; onClicked: { kronos.lendo(); e.aberta = pg.n } }
        Column { id: cp; x: 16; y: 16; width: parent.width - 32; spacing: 10
            Row { spacing: 10; width: parent.width
                Rectangle { width: 38; height: 38; radius: 19; color: e.tintas[pg.n % 6]; Txt { anchors.centerIn: parent; font.weight: Font.DemiBold; text: (pg.f.nome || "?")[0] } }
                Column { width: parent.width - 48; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; tam: 15; font.weight: Font.DemiBold; text: pg.f.nome || "" } Txt { width: parent.width; tam: 13; opacity: .72; text: pg.f.site || "" } } }
            Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: pg.inteira ? 5 : 2; tam: 18; font.weight: Font.DemiBold; text: pg.f.titulo || "" }
            Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: pg.inteira ? 14 : 3; tam: pg.inteira ? 17 : 15; opacity: .82; text: pg.f.trecho || "" } } }
    Component { id: fontes; Placa { height: cf.height + 44; readonly property var l: e.c.fontes || []; id: fo
        Column { id: cf; x: 22; y: 22; width: parent.width - 44; spacing: 16
            Item { width: parent.width; height: 32
                Icone { x: 4; text: e.aberta < 0 ? "travel_explore" : "article"; tam: 27; anchors.verticalCenter: parent.verticalCenter } Txt { x: 42; tam: 20; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter; text: e.aberta < 0 ? "De onde veio" : "O que a página diz" }
                Txt { anchors.right: parent.right; anchors.rightMargin: 4; tam: 14; opacity: .76; anchors.verticalCenter: parent.verticalCenter; text: fo.l.length + (fo.l.length === 1 ? " página" : " páginas") } }
            Grid { visible: e.aberta < 0; width: parent.width; columns: fo.l.length > 1 ? 2 : 1; spacing: 12
                Repeater { model: fo.l.slice(0, e.todas ? 6 : 4); Pagina { required property var modelData; required property int index; width: fo.l.length > 1 ? (cf.width - 12) / 2 : cf.width; f: modelData; n: index } } }
            Pagina { visible: e.aberta >= 0; inteira: true; width: parent.width; n: Math.max(0, e.aberta); f: fo.l[n] || ({}) }
            BotaoTexto { visible: e.aberta >= 0; width: parent.width; texto: "Voltar"; onTocou: { kronos.lendo(); e.aberta = -1 } }
            Item { visible: e.aberta < 0 && !e.todas && fo.l.length > 4; width: parent.width; height: 36
                Row { anchors.centerIn: parent; spacing: 4; Txt { font.weight: Font.DemiBold; text: fo.l.length === 5 ? "Mais 1 página" : "Mais " + (fo.l.length - 4) + " páginas" } Icone { text: "chevron_right"; tam: 22 } }
                MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: { kronos.lendo(); e.todas = true } } } } } }

    Component { id: espera; Placa { height: ce.height + 44
        Column { id: ce; x: 22; y: 22; width: parent.width - 44; spacing: 16
            Row { x: 4; spacing: 10; Icone { text: "travel_explore"; tam: 27 } Txt { tam: 20; font.weight: Font.DemiBold; text: "Procurando na internet…" } }
            Grid { width: parent.width; columns: 2; spacing: 12
                SequentialAnimation on opacity { running: e.visible; loops: Animation.Infinite; NumberAnimation { to: .45; duration: 700; easing.type: Easing.InOutQuad } NumberAnimation { to: 1; duration: 700; easing.type: Easing.InOutQuad } }
                Repeater { model: 4; Rectangle { width: (ce.width - 12) / 2; height: 210; radius: 20; color: e.claro } } } } } }

    Component { id: sem; Placa { height: cn.height + 74
        Column { id: cn; x: 24; y: 44; width: parent.width - 48; spacing: 12
            Rectangle { width: 84; height: 84; radius: 42; color: "#B5443C"; anchors.horizontalCenter: parent.horizontalCenter; Icone { anchors.centerIn: parent; text: e.c.net ? e.c.tempo ? "cloud_off" : "search_off" : "wifi_off"; tam: 42 } }
            Txt { width: parent.width; topPadding: 6; horizontalAlignment: Text.AlignHCenter; tam: 22; font.weight: Font.DemiBold; text: e.c.tempo ? "Não consegui ver a previsão" : "Não consegui pesquisar" }
            Txt { width: Math.min(440, parent.width); anchors.horizontalCenter: parent.horizontalCenter; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .82; text: (e.c.net ? (e.c.tempo ? "O serviço do tempo não respondeu." : "A página de pesquisa não respondeu.") : "A casa está sem internet.") + " Luzes, câmeras e música guardada continuam funcionando." } } } }
}
