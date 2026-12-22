import QtQuick
// Alt+Tab: solta o Alt e abre. Quem esta na tela vem primeiro; dois apps juntos contam como um
Item {
    id: t
    anchors.fill: parent
    property var itens: []
    property int sel: 0
    property var recentes: []        // uids, do mais novo para o mais velho
    readonly property bool aberta: itens.length > 0
    visible: opacity > 0; opacity: aberta ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 110 } }
    Connections { target: raiz; function onVersaoChanged() { var l = (raiz.ehSolta(raiz.foco) ? [raiz.foco] : []).concat([raiz.a, raiz.b].filter(u => u)); t.recentes = l.concat(t.recentes.filter(u => l.indexOf(u) < 0)) } }
    function monta() {
        var vivos = []; for (var i = 0; i < raiz.janelas.count; i++) { var j = raiz.janelas.get(i); if (raiz.aberto(j.ident)) vivos.push(j.uid) }
        var l = recentes.filter(u => vivos.indexOf(u) >= 0); vivos.forEach(u => { if (l.indexOf(u) < 0) l.push(u) })
        var out = [], par = raiz.dividida && raiz.a && raiz.b
        if (par) out.push([raiz.a, raiz.b])
        l.forEach(u => { if (!(par && (u === raiz.a || u === raiz.b))) out.push([u]) })
        return out.slice(0, 9) }
    function anda(d) {
        if (descansa.aberto) descansa.fecha()
        if (!aberta) { var l = monta(); if (!l.length) return raiz.avisa("Nenhum app aberto"); itens = l; sel = raiz.livre ? 0 : Math.min(1, l.length - 1) }
        else sel = (sel + d + itens.length) % itens.length
        solta.restart() }
    function abre(k) { if (!aberta) return; var x = itens[k === undefined ? sel : k]; itens = []; solta.stop(); raiz.gaveta = false; raiz.central = false; if (x.length === 1 && raiz.soltas[x[0]]) raiz.solta(x[0]); else if (x.length === 1) raiz.poe(x[0], "cheia"); else raiz.versao++ }
    function fecha() { itens = []; solta.stop() }
    Timer { id: solta; interval: 6000; onTriggered: t.fecha() }     // sem soltar o Alt (teclado desligado no meio)
    MouseArea { anchors.fill: parent; enabled: t.aberta; onClicked: t.fecha() }
    Rectangle { anchors.centerIn: parent; width: g.width + 32; height: g.height + 32; radius: 30; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .15)
        Grid { id: g; x: 16; y: 16; spacing: 12; columns: Math.min(3, Math.max(1, t.itens.length))
            Repeater { model: t.itens
                Rectangle { id: c; required property int index; required property var modelData; readonly property var ids: modelData.map(u => raiz.identDe(u))
                    width: 196; height: 150; radius: 22; color: index === t.sel ? Qt.alpha(raiz.realce, .22) : Qt.rgba(1, 1, 1, .08); border.width: index === t.sel ? 3 : 0; border.color: raiz.realce
                    Row { anchors.horizontalCenter: parent.horizontalCenter; y: 26; spacing: 8; Repeater { model: c.ids; Bolinha { required property string modelData; ident: modelData; tam: c.ids.length > 1 ? 60 : 72 } } }
                    Txt { width: parent.width - 20; x: 10; y: 112; horizontalAlignment: Text.AlignHCenter; tam: 15; font.weight: Font.DemiBold; text: c.ids.length > 1 ? "Os dois juntos" : (raiz.app(c.ids[0]) || {}).nome || c.ids[0] }
                    MouseArea { anchors.fill: parent; onClicked: t.abre(c.index) } } } } }
}
