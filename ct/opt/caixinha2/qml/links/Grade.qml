import QtQuick
import ".."
import "../pecas"
// os grupos e o deck de links: serve na pagina, no flutuante e na central
Item { id: g; property bool editando: false; property real alvo: 118; property real largo: 158; property string grupo
    readonly property var grupos: { var l = []; for (var i of lk.itens) if (i.grupo && l.indexOf(i.grupo) < 0) l.push(i.grupo); return l }
    onGruposChanged: if (grupo && grupos.indexOf(grupo) < 0) grupo = ""
    readonly property var vistos: grupo ? lk.itens.filter(i => i.grupo === grupo) : lk.itens
    signal edita(var d)
    signal abriu()
    // com um grupo aberto, so os dele trocam de lugar entre si
    function arruma(l) { if (!grupo) return lk.guarda(l); var n = 0; lk.guarda(lk.itens.map(i => i.grupo === grupo ? l[n++] : i)) }
    Flickable { id: ch; visible: g.grupos.length > 0; width: parent.width; height: visible ? 42 : 0; contentWidth: rw.width; clip: true; boundsBehavior: Flickable.StopAtBounds
        Row { id: rw; spacing: 8; Repeater { model: [""].concat(g.grupos); Rectangle { id: q; required property string modelData; readonly property bool on: g.grupo === modelData; width: tq.implicitWidth + 32; height: 42; radius: 21; color: on ? raiz.realce : Qt.rgba(1, 1, 1, .12); Txt { id: tq; anchors.centerIn: parent; text: q.modelData || "Todos"; tam: 14; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white" } MouseArea { anchors.fill: parent; onClicked: g.grupo = q.modelData } } } } }
    Deck { y: ch.visible ? 54 : 0; width: parent.width; height: parent.height - y; cols: Math.max(2, Math.round(width / g.largo)); alvo: g.alvo; itens: g.vistos; editando: g.editando; peca: Component { Peca {} }
        onTocou: d => { if (g.editando) return g.edita(d); wd.abreLink(d.url); g.abriu() }
        onSegurou: g.editando = true
        onTirou: d => raiz.pergunta("Apagar " + d.nome + "?", "O link sai da caixinha.", "Apagar", () => lk.tira(d.id))
        onMudou: l => g.arruma(l)
        onNovo: g.edita({ grupo: g.grupo }) }
    Txt { visible: !g.vistos.length && !g.editando; y: 70; width: parent.width; horizontalAlignment: Text.AlignHCenter; opacity: .75; text: "Nenhum link guardado ainda" } }
