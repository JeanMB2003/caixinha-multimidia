import QtQuick
import ".."
import "../pecas"
import "../arquivos" as Ar
// Player de musica: as que estao na caixinha, por musica, album, artista ou pasta
Item { id: p; property bool noFloat: false; property string aba: "t"; property string dentro; property bool buscando: false; readonly property real mg: width < 560 ? 14 : 22; readonly property bool tem: !!ms.faixa.p
    onVisibleChanged: if (visible) ms.procura()
    Component.onCompleted: ms.procura()
    readonly property string js: JSON.stringify(ms.lista); property var todas: []; onJsChanged: todas = JSON.parse(js)      // so redesenha se mudou de verdade
    readonly property var campo: ({ al: "al", a: "a", np: "pasta" })
    readonly property string q: raiz.simples(cb.texto.trim())
    readonly property var lista: { var l = todas; if (dentro) l = l.filter(f => f[campo[aba]] === dentro).sort((x, y) => aba === "al" ? x.n - y.n : 0); if (q) l = l.filter(f => raiz.simples(f.t + " " + f.a + " " + f.al).indexOf(q) >= 0); return l }
    readonly property var grupos: { if (aba === "t" || dentro) return []; var m = {}, r = [], c = campo[aba]; for (var f of todas) { var k = f[c]; if (!k) continue; if (!m[k]) { m[k] = { k: k, n: aba === "np" ? f.np : k, c: "", q: 0 }; r.push(m[k]) } m[k].q++; if (!m[k].c) m[k].c = f.capa } return r.sort((a, b) => a.n.localeCompare(b.n)) }
    readonly property bool emGrupos: aba !== "t" && !dentro && !q
    function toca(i) { ms.tocaLista(lista.map(f => f.p), i) }
    Item { x: p.mg; y: 8; width: p.width - 2 * p.mg; height: p.height - 8
        Ar.Cabeca { id: cab; titulo: p.dentro ? (p.aba === "np" ? p.dentro.split("/").pop() : p.dentro) : p.noFloat ? (p.todas.length ? p.todas.length + (p.todas.length === 1 ? " música" : " músicas") : "Nenhuma música") : "Música"; sub: p.dentro ? p.lista.length + (p.lista.length === 1 ? " música" : " músicas") : ""; volta: !!p.dentro; onVoltou: p.dentro = ""
            Redondo { icone: p.buscando ? "close" : "search"; tam: 46; onTocou: { p.buscando = !p.buscando; if (p.buscando) cb.foca(); else { cb.texto = ""; cb.larga() } } } Redondo { visible: p.lista.length > 1 && !p.emGrupos; icone: "shuffle"; destaque: ms.ale; tam: 46; onTocou: { if (!ms.ale) { ms.aleatorio(); p.toca(Math.floor(Math.random() * p.lista.length)) } else ms.aleatorio() } } }
        Campo { id: cb; visible: p.buscando; y: cab.height; width: parent.width; icone: "search"; dica: "Título, artista ou álbum" }
        Fichas { id: fx; visible: !p.buscando && !p.dentro; y: cab.height; opcoes: [["t", "Músicas"], ["al", "Álbuns"], ["a", "Artistas"], ["np", "Pastas"]]; valor: p.aba; onMudou: v => { p.aba = v; p.dentro = "" } }
        readonly property int passo: ["t", "al", "a", "np"].indexOf(p.aba) + (p.dentro ? 10 : 0)
        Entra { alvo: ls; ao: ls.parent.passo } Entra { alvo: gg; ao: ls.parent.passo }
        ListView { id: ls; visible: !p.emGrupos; y: cab.height + (p.dentro && !p.buscando ? 0 : 58); width: parent.width; height: parent.height - y; clip: true; boundsBehavior: Flickable.StopAtBounds; bottomMargin: 140; model: p.lista; delegate: Linha { required property var modelData; required property int index; width: ls.width; f: modelData; onTocou: if (on) ms.faz("alterna"); else p.toca(index) } }
        GridView { id: gg; visible: p.emGrupos; y: cab.height + 58; width: parent.width; height: parent.height - y; clip: true; boundsBehavior: Flickable.StopAtBounds; bottomMargin: 140; model: p.grupos; readonly property int cols: Math.max(2, Math.floor(width / 260)); cellWidth: width / cols; cellHeight: cellWidth + 46
            delegate: Item { id: gi; required property var modelData; width: gg.cellWidth; height: gg.cellHeight; Capa { x: 6; y: 6; width: parent.width - 12; height: width; raio: 22; url: gi.modelData.c } Txt { x: 10; y: parent.width - 2; width: parent.width - 20; text: gi.modelData.n; font.weight: Font.DemiBold } Txt { x: 10; y: parent.width + 20; tam: 13; opacity: .7; text: gi.modelData.q + (gi.modelData.q === 1 ? " música" : " músicas") } MouseArea { anchors.fill: parent; onClicked: p.dentro = gi.modelData.k } } }
        Column { visible: p.emGrupos ? !p.grupos.length : !p.lista.length; anchors.centerIn: parent; width: parent.width - 80; spacing: 12; Icone { anchors.horizontalCenter: parent.horizontalCenter; text: "music_note"; tam: 80; opacity: .5 } Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: .78; text: ms.lendo ? "Procurando músicas…" : p.q ? "Nada com esse nome" : p.todas.length ? "Essas músicas não dizem " + (p.aba === "al" ? "o álbum" : "o artista") : "Nenhuma música na caixinha ainda. Ponha na pasta Músicas." } } }
    Rectangle { visible: p.tem; x: 14; width: p.width - 28; height: 80; y: p.height - height - 32; radius: 26; color: Qt.lighter(raiz.painel, 1.35); border.width: 1; border.color: Qt.rgba(1, 1, 1, .18); MouseArea { anchors.fill: parent; onClicked: to.aberta = true }
        Capa { x: 14; width: 54; height: 54; anchors.verticalCenter: parent.verticalCenter; url: ms.faixa.capa || "" } Txt { x: 84; y: 18; width: parent.width - 230; text: ms.faixa.t || ""; font.weight: Font.DemiBold } Txt { x: 84; y: 42; width: parent.width - 230; tam: 13; opacity: .72; text: ms.faixa.a || "Artista desconhecido" }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 8; Redondo { icone: ms.toca ? "pause" : "play_arrow"; destaque: true; tam: 52; onTocou: ms.faz("alterna") } Redondo { icone: "skip_next"; tam: 52; onTocou: ms.faz("prox") } }
        Rectangle { x: 26; anchors.bottom: parent.bottom; height: 3; radius: 2; color: raiz.realce; width: (parent.width - 52) * (ms.dur > 0 ? Math.min(1, ms.pos / ms.dur) : 0) } }
    Tocando { id: to; width: p.width; height: p.height } }
