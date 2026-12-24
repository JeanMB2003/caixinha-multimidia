import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// tudo o que pede atencao, do mais urgente ao menos
Tela { id: t; titulo: "Avisos da casa"; readonly property var l: T.avisos(dv.v); sub: l.length ? l.length + " para ver" : "Tudo certo"
    Caixa { visible: t.l.length > 0; Repeater { model: t.l.length; Lin { required property int index; readonly property var q: t.l[index] || ({}); risco: index > 0; icone: q.icone || "info"; cor: q.cor || "#5F6B8A"; nome: q.nome || ""; sub: q.sub || ""; seta: true; onTocou: dv.vai(q.ref, q.num, q.pagina) } } }
    Vazio { visible: !t.l.length; icone: "check"; cor: "#2FA866"; titulo: "Tudo certo"; texto: "Nenhum aparelho precisa de você agora." } }
