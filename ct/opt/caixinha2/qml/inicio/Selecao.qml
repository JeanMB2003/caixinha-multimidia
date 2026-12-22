import QtQuick
import ".."
// caixa de selecao do mouse, como no Windows, e a barra do que da para fazer com os marcados
Item { id: s; anchors.fill: parent; z: 6
    property bool ativa: false
    property point a; property point b
    readonly property rect r: Qt.rect(Math.min(a.x, b.x), Math.min(a.y, b.y), Math.abs(a.x - b.x), Math.abs(a.y - b.y))
    function comeca(x, y) { a = Qt.point(x, y); b = a; ini.marcados = [] }
    function leva(x, y) { if (!ativa && Math.hypot(x - a.x, y - a.y) < 8) return; ativa = true; b = Qt.point(x, y)
        var l = [], pag = ini.pagina, q = r; for (var i = 0; i < ini.model.count; i++) { var o = ini.model.get(i); if (o.pag !== pag || o.fixo) continue; var it = ini.itemDe(o.uid), X = it.x - pag * ini.width; if (X < q.x + q.width && X + it.width > q.x && it.y < q.y + q.height && it.y + it.height > q.y) l.push(o.uid) }
        if (String(l) !== String(ini.marcados)) ini.marcados = l }
    function solta() { ativa = false }
    Rectangle { visible: s.ativa; x: s.r.x; y: s.r.y; width: s.r.width; height: s.r.height; radius: 6; color: Qt.alpha(raiz.realce, .18); border.width: 1; border.color: raiz.realce }
    readonly property var l: ini.marcados
    readonly property var tipos: l.map(u => (ini.pega(u) || { tipo: "" }).tipo)
    readonly property bool soApps: l.length > 1 && tipos.every(t => t === "app" || t === "pasta") && tipos.indexOf("app") >= 0
    readonly property bool soWidgets: l.length > 1 && tipos.every(t => ini.agrupavel(t))
    Rectangle { visible: !s.ativa && s.l.length > 0 && ini.levado === "" && !ini.editando; width: ln.width + 28; height: 64; radius: 26; color: raiz.barraCor; border.width: 1; border.color: Qt.rgba(1, 1, 1, .12); anchors.horizontalCenter: parent.horizontalCenter; y: embaixo ? 14 : parent.height - 160
        readonly property bool embaixo: s.l.some(u => { var o = ini.pega(u); return o && ini.my + (o.lin + ini.casasH(o.lh)) * ini.ph > s.height - 172 })      // nunca em cima dos marcados
        MouseArea { anchors.fill: parent }
        Row { id: ln; spacing: 8; anchors.centerIn: parent
            Txt { text: s.l.length + (s.l.length === 1 ? " marcado" : " marcados"); tam: 15; font.weight: Font.DemiBold; height: 44; verticalAlignment: Text.AlignVCenter; leftPadding: 8; rightPadding: 4 }
            BotaoTexto { visible: s.soApps; height: 44; icone: "create_new_folder"; texto: "Pasta"; destaque: true; onTocou: ini.juntaMarcados() }
            BotaoTexto { visible: s.soWidgets; height: 44; icone: "library_add"; texto: "Agrupar"; destaque: true; onTocou: ini.juntaMarcados() }
            BotaoTexto { height: 44; icone: "delete"; texto: "Remover"; onTocou: { var q = s.l; ini.marcados = []; q.forEach(u => ini.remove(u)) } }
            Redondo { icone: "close"; tam: 44; onTocou: ini.marcados = [] } } }
}
