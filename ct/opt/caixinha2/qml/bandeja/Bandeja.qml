import QtQuick
import ".."
// a bandeja: icones dos programas do Linux (chegam sozinhos) e os apps que a pessoa deixou aqui
Rectangle { id: p
    readonly property var itens: JSON.parse(bj.itens)
    readonly property bool novidade: itens.some(x => x.novos > 0 || x.chama)
    property bool escolhe: false
    property string dica
    readonly property int n: itens.length + (bj.dentro ? 1 : 0)
    width: 392; readonly property int linhas: Math.max(1, Math.ceil(n / 5))
    height: escolhe ? 600 : Math.min(6.5, linhas) * 72 + 24 + 62; radius: 28; clip: true; Behavior on height { enabled: p.visible; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    x: raiz.width - width - 8; y: (raiz.teclado ? tecladoItem.y : raiz.height - 74) - height - 12
    color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
    enabled: raiz.bandeja; opacity: raiz.bandeja ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 150 } }
    transform: Translate { y: raiz.bandeja ? 0 : 16; Behavior on y { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } } }
    onVisibleChanged: if (!visible) { escolhe = false; dica = "" }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }

    // -- abrir: cada app do jeito dele. Tocar de novo no que esta a vista guarda
    function abre(d) {
        raiz.bandeja = false
        var id = d.app, u = id ? raiz.uidDe(id) : 0, jan = !!id && bj.modo(id) === "janela"
        if (jan && centralItem.paginaDe[id]) return centralItem.abreApp(id)      // o mesmo flutuante da central
        if (id === "ajustes" && jan) return ajustesSolto.aberto ? ajustesSolto.aberto = false : ajustesSolto.abre("")
        if (id && raiz.visivel(id)) { if (raiz.foco === u || !raiz.ehSolta(u)) return raiz.minimiza(u); return raiz.traz(u) }
        if (jan) raiz.daBandeja = id
        // programa guardado sem janela: quem abre a janela e ele mesmo
        if (d.linux && !u) { if (d.menu) return menu(d, null); if (id) { raiz.espera[id] = jan ? "janela" : "cheia"; if (jan) voo.abre(id, raiz.lugarDe("janela", id), null); else abertura.abre(id, null) } return bj.toca(d.chave) }
        if (jan) raiz.abreSolto(id); else raiz.mostra(id, "cheia") }
    function abreChave(c) { var d = itens.find(x => x.chave === c); if (d) abre(d); else if (centralItem.paginaDe[c]) centralItem.abreApp(c) }

    // -- menu: o do proprio programa e, embaixo, como ele abre
    property var pedido: null
    function menu(d, item) { var o = item ? item.mapToItem(raiz, item.width / 2, 8) : Qt.point(raiz.width - 120, raiz.height - 140); pedido = { d: d, x: o.x, y: o.y }; if (d.linux) bj.pedeMenu(d.chave); else mostra([]) }
    Connections { target: bj; function onSoMenu(c) { var d = p.itens.find(x => x.chave === c); if (d) { raiz.bandeja = true; p.menu(d, null) } }
        function onMenuPronto(c, t) { if (p.pedido && p.pedido.d.chave === c) p.mostra(JSON.parse(t)) } }
    function mostra(l) { var d = pedido.d, m = l.map(x => x.risco ? null : [x.marca === 1 ? "check" : x.id < 0 ? "chevron_right" : "", x.texto, () => { if (x.liga) { raiz.bandeja = false; if (d.app) raiz.daBandeja = d.app; if (d.app && !raiz.uidDe(d.app)) raiz.espera[d.app] = bj.modo(d.app); bj.clica(d.chave, x.id) } }])
        if (!d.linux) m.push(["open_in_new", "Abrir", () => p.abre(d)])
        if (d.app) { if (m.length) m.push(null); var j = bj.modo(d.app) === "janela"; m.push([j ? "fullscreen" : "picture_in_picture", j ? "Passar a abrir em tela inteira" : "Passar a abrir no flutuante", () => bj.trocaModo(d.app)]) }
        if (!d.linux) m.push(["remove_circle", "Tirar da bandeja", () => bj.poe(d.app, false)])
        else m.push(["close", "Encerrar o programa", () => raiz.pergunta("Encerrar " + d.nome + "?", "Ele para de rodar e não avisa mais nada até ser aberto de novo.", "Encerrar", () => bj.encerra(d.chave))])
        menuApp.abreCom(m, pedido.x, pedido.y, pedido.y + 56); menuApp.de = "barra"; pedido = null }

    Flickable { id: gr1; visible: !p.escolhe; x: 14; y: 12; width: 360; height: p.height - 86; contentHeight: p.linhas * 72; clip: true; interactive: contentHeight > height + 1; boundsBehavior: Flickable.StopAtBounds; Grid { columns: 5
        Repeater { model: p.itens.length; Icone1 { id: ic; required property int index; d: p.itens[index] || ({ app: "", nome: "", img: "", novos: 0 }); width: 72; height: 72; onTocou: p.abre(d); onMenu: p.menu(d, ic) } }
        Item { visible: bj.dentro; width: 72; height: 72; Redondo { anchors.centerIn: parent; tam: 48; icone: "keyboard"; onTocou: { raiz.bandeja = false; raiz.teclado = !raiz.teclado } } } } }
    Txt { visible: !p.escolhe && !p.n; x: 24; y: 36; text: "Nenhum app aqui ainda"; opacity: .7 }
    Item { visible: !p.escolhe; x: 16; width: parent.width - 32; height: 54; anchors.bottom: parent.bottom; anchors.bottomMargin: 6
        Rectangle { width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .12) }
        Txt { x: 6; width: parent.width - 60; anchors.verticalCenter: parent.verticalCenter; tam: 14; opacity: .75; text: p.dica || (p.itens.length === 1 ? "1 app" : p.itens.length + " apps") }
        Redondo { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; tam: 42; icone: "add"; onTocou: p.escolhe = true } }
    Entra { alvo: esc; ao: p.escolhe ? 1 : 0 } Entra { alvo: gr1; ao: p.escolhe ? 1 : 0 }
    Item { id: esc; visible: p.escolhe; anchors.fill: parent; anchors.margins: 16
        Redondo { id: vo; tam: 42; icone: "arrow_back"; onTocou: p.escolhe = false } Txt { x: 56; anchors.verticalCenter: vo.verticalCenter; text: "Apps da bandeja"; tam: 18; font.weight: Font.DemiBold }
        Loader { active: p.escolhe; y: 54; width: parent.width; height: parent.height - 54; source: "Escolher.qml" } }
}
