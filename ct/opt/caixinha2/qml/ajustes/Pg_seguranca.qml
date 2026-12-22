import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12; property bool novo: false; property string um
    Pin { visible: p.novo; anchors.horizontalCenter: parent.horizontalCenter; novo: true; titulo: p.um ? "Digite de novo" : "Escolha 4 números"; onDigitou: n => { if (!p.um) p.um = n; else { if (p.um === n) { aj.trocaPin(n); a.aberto = true; cx.aviso("PIN guardado"); p.novo = false } else cx.aviso("Não bateu, tente de novo"); p.um = "" } } }
    Caixa { visible: !p.novo; Lin { icone: "lock"; cor: "#1F9D63"; nome: "PIN"; sub: aj.temPin ? "Criado" : "Ainda não tem"; BotaoTexto { height: 40; visible: aj.temPin; texto: "Tirar"; onTocou: raiz.pergunta("Tirar o PIN?", "O descanso e as conexões deixam de pedir.", "Tirar", () => aj.trocaPin("")) } BotaoTexto { height: 40; texto: aj.temPin ? "Trocar" : "Criar"; destaque: true; onTocou: { p.um = ""; p.novo = true } } } }
    Caixa { visible: aj.temPin && !p.novo; Lin { nome: "Para sair do descanso"; Chave { valor: !!aj.v.pin_descanso; onMudou: v => aj.muda("pin_descanso", v) } } Lin { nome: "Para abrir as Conexões"; sub: "Onde ficam os endereços e tokens"; Chave { valor: !!aj.v.pin_conexoes; onMudou: v => aj.muda("pin_conexoes", v) } } } }
