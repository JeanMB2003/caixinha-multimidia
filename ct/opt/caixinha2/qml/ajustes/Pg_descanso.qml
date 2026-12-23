import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12; readonly property var d: aj.v.d
    component Liga: Lin { id: l; property string k; Chave { valor: !!p.d[l.k]; onMudou: v => aj.muda("d." + l.k, v) } }
    BotaoTexto { width: parent.width; icone: "bedtime"; texto: "Abrir agora"; destaque: true; onTocou: acoes.faz("descanso") }
    Caixa { Liga { k: "ativo"; nome: "Abrir sozinho"; sub: "Com a tela parada e sem música" } Fichas { visible: !!p.d.ativo; bottomPadding: 10; opcoes: [[1, "1 min"], [3, "3 min"], [5, "5 min"], [10, "10 min"], [30, "30 min"]]; valor: p.d.minutos; onMudou: v => aj.muda("d.minutos", v) } }
    Caixa { Liga { k: "escurecer"; nome: "Escurecer depois"; sub: "Fica só o relógio fraquinho" } Fichas { visible: !!p.d.escurecer; bottomPadding: 10; opcoes: [[1, "1 min"], [2, "2 min"], [5, "5 min"], [10, "10 min"], [30, "30 min"]]; valor: p.d.escuro_min; onMudou: v => aj.muda("d.escuro_min", v) } Liga { k: "brilho_noite"; nome: "Brilho no mínimo à noite"; sub: "Quando estiver escuro, no horário do modo noturno" } }
    Caixa { Liga { k: "antiburn"; nome: "Proteger a tela"; sub: "O relógio anda devagar para não marcar" } Liga { k: "dois_toques"; nome: "Dois toques para sair do escuro"; sub: "O primeiro só acorda" } Liga { k: "musica_sai"; nome: "Sair quando a música começar" } Liga { k: "player"; nome: "Mostrar a música"; sub: "Um player pequeno embaixo do relógio" } Lin { nome: "Pedir o PIN para sair"; sub: aj.temPin ? "" : "Crie um PIN em Segurança"; Chave { enabled: aj.temPin; valor: aj.temPin && !!aj.v.pin_descanso; onMudou: v => aj.muda("pin_descanso", v) } } } }
