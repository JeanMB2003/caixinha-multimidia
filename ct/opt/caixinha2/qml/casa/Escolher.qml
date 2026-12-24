import QtQuick
import ".."
import "../pecas"
import "../links" as Li
// o que entra no deck
Rectangle { id: e; color: raiz.painel; radius: 18; property string tipo: "ha"; property string q; signal poe(var d); signal fecha(); MouseArea { anchors.fill: parent; onWheel: {} }
    function limpo(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }
    readonly property string t: { var f = x => !q || limpo(x.n).indexOf(limpo(q)) >= 0, l = []
        if (tipo === "ha" || tipo === "cena") l = Object.values(raiz.aparelhos).filter(a => (["scene", "script", "button", "input_button"].indexOf(a.dom) >= 0) === (tipo === "cena")).map(a => ({ t: "ha", k: a.id, n: a.nome, s: a.area || "", ic: a.ic })).concat(tipo === "ha" ? pn.outros.map(c => ({ t: "ap", k: c.ref, n: c.nome, s: c.area, ic: c.dom === "cover" ? "blinds" : "speed", w: 2, h: 1 })) : [])
        else if (tipo === "cam") l = pn.cams.map(c => ({ t: "cam", k: c.ref, n: c.nome, s: "Girar, holofote e sirene", ic: "videocam", w: 2, h: 1 })).concat([{ t: "player", k: "", n: "Música", s: "Capa, tempo e botões", ic: "music_note", w: 4, h: 1 }])
        else if (tipo === "link") l = lk.itens.map(i => ({ t: "link", k: i.id, n: i.nome, s: "", ic: "link" })); else l = cx.apps.map(a => ({ t: "app", k: a.id, n: a.nome, s: "", ic: "apps" }))
        return JSON.stringify(l.filter(f).sort((a, b) => a.n.localeCompare(b.n)).slice(0, 80)) }
    Txt { x: 2; y: 8; text: "Adicionar ao deck"; tam: 18; font.weight: Font.DemiBold } Redondo { icone: "close"; tam: 40; anchors.right: parent.right; onTocou: e.fecha() }
    Fichas { id: fc; y: 50; width: parent.width; opcoes: [["ha", "Aparelhos"], ["cena", "Cenas"], ["cam", "Câmera e música"], ["link", "Links"], ["app", "Apps"]]; valor: e.tipo; onMudou: v => e.tipo = v }
    Campo { id: cp; y: fc.y + fc.height + 10; width: parent.width; icone: "search"; dica: "Buscar pelo nome"; onEscreveu: s => e.q = s; onPronto: s => e.q = s }
    ListView { y: cp.y + 58; width: parent.width; height: parent.height - y; clip: true; model: JSON.parse(e.t); boundsBehavior: Flickable.StopAtBounds
        delegate: Lin { id: l; required property var modelData; width: ListView.view.width; icone: modelData.ic; nome: modelData.n; sub: modelData.s; toca: true; onTocou: e.poe({ t: modelData.t, k: modelData.k, w: modelData.w || 1, h: modelData.h || 1 }); Icone { text: "add"; tam: 24 } } } }
