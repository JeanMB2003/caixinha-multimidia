import QtQuick
import ".."
import "../pecas"
import "../casa" as Casa
import "Tipos.js" as T
// acabou de adicionar. Os novos entram so em "Tudo"; o Meu deck e com a pessoa
Tela { id: t; temVolta: false; titulo: "Pronto"; sub: "Já estão na Casa"; readonly property var aps: dv.meus.filter(a => dv.novos.indexOf(a.ref) >= 0); readonly property int n: aps.length
    // em texto: a casa fala o tempo todo, e os quadros so mudam quando a lista muda
    readonly property string idsT: { const l = []; aps.forEach(a => { const u = (a.luzes || []).filter(x => x.dp); (u.length ? u.map(x => x.num) : [""]).forEach(x => { const i = dv.casa.idDe(a, x); if (i) l.push(i) }) }); return JSON.stringify(l) }
    readonly property var ids: JSON.parse(idsT); readonly property bool todos: ids.length > 0 && ids.every(i => dv.casa.noDeck.indexOf(i) >= 0); readonly property var falta: T.avisos({ meus: aps }).filter(x => x.pagina === "ajustes")
    botao: "Ver na Casa"; onConfirmou: { dv.casa.tela = "lista"; dv.sai() } botao2: "Adicionar outro"; onSegundo: dv.adiciona()
    Recado { tom: "#2FA866"; icone: "check_circle"; titulo: t.n > 1 ? t.n + " aparelhos novos na Casa" : "Aparelho novo na Casa"; texto: "Também já aparecem no app do Windows e já atendem por voz." }
    Grid { id: g; width: parent.width; columns: 2; spacing: 10; Repeater { model: t.ids; Casa.Aparelho { required property string modelData; ident: modelData; width: (g.width - 10) / 2 } } }
    Caixa { visible: t.ids.length > 0; Lin { icone: "push_pin"; cor: "#c98a0c"; nome: t.todos ? "No Meu deck" : "Pôr também no Meu deck"; sub: t.todos ? "Dá para tirar quando quiser" : "Fica à mão, na primeira aba da Casa"; Chave { valor: t.todos; onMudou: v => dv.casa.poeNoDeck(t.ids, v) } } }
    Caixa { visible: t.falta.length > 0; Lin { icone: "edit"; cor: "#3b86dc"; nome: "Falta dar nome a algumas teclas"; sub: "Pode ser depois: fica um aviso na Casa"; seta: true; onTocou: dv.vai(t.falta[0].ref, t.falta[0].num, "ajustes") } } }
