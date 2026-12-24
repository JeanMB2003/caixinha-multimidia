import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
Tela { id: s; temVolta: false; titulo: "Pronto"; readonly property var a: dv.alvo; readonly property bool mesma: !!dv.tr.mesma; readonly property var luzes: a.luzes || []; readonly property int sem: luzes.filter(l => !l.dp).length
    botao: "Concluir"; onConfirmou: dv.conclui(); botao2: mesma ? "" : "Desfazer"; onSegundo: { dv.qual = a.ref; dv.pagina = "ap"; dt.faz("desfaz", { ref: a.ref }) }
    Recado { tom: "#2FA866"; icone: "check_circle"; titulo: s.mesma ? "Era o mesmo aparelho" : "Troca feita"; texto: s.mesma ? "Já está tudo funcionando de novo. Não precisou escolher nada." : "O aparelho novo agora é “" + (T.unica(s.a).nome || "") + "”." }
    Caixa { visible: s.luzes.length > 0; Repeater { model: s.luzes.length; Lin { id: l; required property int index; readonly property var q: s.luzes[index] || ({}); risco: index > 0; icone: q.uso === "tomada" ? "power" : "lightbulb"; cor: !q.dp ? "#5F6B8A" : q.uso === "tomada" ? "#149a72" : "#c98a0c"; nome: q.nome || ""; sub: !q.dp ? "Sem tecla: esperando" : [q.area, T.estado(s.a).texto].filter(x => !!x).join(" · ")
        Chave { visible: !!l.q.dp; enabled: !!s.a.ligado; valor: l.q.v === true; onMudou: v => dv.manda(s.a.ref, l.q.dp, v) } } } }
    Caixa { Lin { icone: "mic"; cor: "#6a5ae0"; nome: s.sem ? "Por voz" : "Por voz, nada muda"; sub: s.sem ? "As que têm tecla continuam iguais. As outras não acendem por enquanto" : "Os nomes são os mesmos, então os pedidos continuam valendo" } } }
