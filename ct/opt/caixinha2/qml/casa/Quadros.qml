import QtQuick
import ".."
import "../pecas"
import "../links" as Li
import "../central" as Ce
// o deck: aparelhos, cameras (so controle), musica, links e apps, do tamanho que quiser
Item { id: p; property bool editando: false; property bool escolhendo: false; property string marcado
    readonly property var itens: pn.itens
    function guarda(l) { pn.guarda(l) }
    function poe(d) { var id = d.t + ":" + (d.k || ""); if (itens.some(i => i.id === id)) return cx.aviso("Já está no deck"); guarda(itens.concat([Object.assign({ id: id, w: 1, h: 1 }, d)])); marcado = id }
    onEditandoChanged: if (!editando) { marcado = ""; escolhendo = false; nm.aberto = false }
    component Icq: Rectangle { property string nome; property bool aperta: false; radius: 18; color: Qt.rgba(1, 1, 1, aperta ? .2 : .1); default property alias bola: bb.data; readonly property bool pe: width < 190 && height > 70; Item { id: bb; width: 40; height: 40; x: pe ? (parent.width - 40) / 2 : 14; y: pe ? (parent.height - 62) / 2 : (parent.height - 40) / 2 } Txt { x: pe ? 6 : 64; width: parent.width - x - 6; y: pe ? bb.y + 43 : (parent.height - height) / 2; horizontalAlignment: pe ? Text.AlignHCenter : Text.AlignLeft; text: nome; tam: 13; wrapMode: Text.Wrap; maximumLineCount: 2; lineHeight: .92; font.weight: Font.DemiBold } }
    Component { id: pc; Item { id: pz; property var dado: ({}); property bool apertado: false
        Loader { anchors.fill: parent; sourceComponent: ({ ha: zha, cam: zcam, ap: zcam, player: zpl, link: zli, app: zap })[pz.dado.t] || null }
        Component { id: zha; Quadro { ident: pz.dado.k || ""; extra: pn.consumo(ident); apertado: pz.apertado } }
        Component { id: zcam; Quadro { id: qk; outro: pn.quadro(pz.dado.id || "cam:"); apertado: pz.apertado; sobra: pe ? 0 : 24; Icone { visible: !qk.pe && !qk.a.fora; text: "chevron_right"; tam: 24; color: qk.tinta; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter } } }
        Component { id: zpl; Item { Loader { anchors.centerIn: parent; width: parent.width; sourceComponent: parent.width > 300 ? gde : peq } Component { id: gde; Ce.Tocador {} } Component { id: peq; Row { spacing: 8; Redondo { icone: cx.faixa.tocando ? "pause" : "play_arrow"; destaque: true; tam: Math.min(64, pz.height - 20); onTocou: cx.musica("PlayPause") } Redondo { visible: pz.width > 170; icone: "skip_next"; tam: Math.min(64, pz.height - 20); onTocou: cx.musica("Next") } } } } }
        Component { id: zli; Icq { nome: li.nome || "Link"; aperta: pz.apertado; id: zq; readonly property var li: lk.itens.find(i => i.id === pz.dado.k) || ({}); Li.Selo { tam: 40; dado: zq.li } } }
        Component { id: zap; Icq { nome: (raiz.app(pz.dado.k) || {}).nome || pz.dado.k; aperta: pz.apertado; Bolinha { ident: pz.dado.k; tam: 40 } } } } }
    Deck { id: dk; width: parent.width; height: parent.height; puxa: true; cols: pn.largo && width > 900 ? 8 : 4; alvo: pn.largo ? 112 : 92; itens: p.itens; editando: p.editando; marcado: p.marcado; peca: pc; solta: d => d.t === "player"
        onTocou: d => { if (p.editando) { p.marcado = d.id; if (d.t === "ha") nm.abre(d.k); return } if (d.t === "ha") pn.toca(d.k); else if (d.t === "cam" || d.t === "ap") pn.abre(d.id); else { if (d.t === "app") raiz.mostra(d.k, "cheia"); else if (d.t === "link") { var l = lk.itens.find(i => i.id === d.k); if (l) wd.abreLink(l.url) } pn.saiu() } }
        onSegurou: d => { if (p.editando) return; if (d.t === "ha") pn.abre(d.k); else if (d.t === "cam" || d.t === "ap") pn.abre(d.id); else p.editando = true }
        onTirou: d => p.guarda(p.itens.filter(i => i.id !== d.id)); onMudou: l => p.guarda(l); onNovo: p.escolhendo = true }
    Nome { id: nm }
    Loader { active: p.escolhendo; anchors.fill: parent; source: "Escolher.qml"; onLoaded: { item.poe.connect(d => { p.poe(d); p.escolhendo = false }); item.fecha.connect(() => p.escolhendo = false) } } }
