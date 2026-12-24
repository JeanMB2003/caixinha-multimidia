import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12
    component Liga: Lin { id: l; property string k; Chave { valor: !!aj.v[l.k]; onMudou: v => aj.muda(l.k, v) } }
    Rotulo { text: "Na tela"; BotaoTexto { height: 40; icone: "visibility"; texto: "Ver como fica"; onTocou: acoes.faz("testa_aviso", "") } }
    Caixa { Txt { text: "Tamanho do aviso"; tam: 16; font.weight: Font.DemiBold; height: 38; verticalAlignment: Text.AlignVCenter }
        Fichas { opcoes: [["p", "Pequeno"], ["m", "Médio"], ["g", "Grande"]]; valor: aj.v.notif_tam; onMudou: v => aj.muda("notif_tam", v) }
        Txt { text: "Lugar na tela"; tam: 16; font.weight: Font.DemiBold; height: 44; verticalAlignment: Text.AlignVCenter }
        LugarNaTela { bottomPadding: 10; valor: aj.v.notif_lugar; largo: aj.v.notif_tam === "g"; onMudou: v => aj.muda("notif_lugar", v) } }
    Rotulo { text: "Câmeras" }
    Caixa { Liga { k: "notif_pessoa"; icone: "person"; cor: "#5A4BC0"; nome: "Pessoa" } Liga { k: "notif_carro"; icone: "directions_car"; cor: "#5A4BC0"; nome: "Carro" } Liga { k: "notif_moto"; icone: "two_wheeler"; cor: "#5A4BC0"; nome: "Moto" } Liga { k: "notif_outros"; icone: "pets"; cor: "#5A4BC0"; nome: "Animais e outros"; sub: aj.v.notif_outros ? "Na tela" : "Bichos só ficam guardados na central" } }
    Caixa { Liga { k: "notif_pip"; nome: "Mostrar a câmera ao vivo"; sub: "Desligado, aparece só o aviso" }
        Txt { text: "Quanto tempo na tela"; tam: 16; font.weight: Font.DemiBold; height: 38; verticalAlignment: Text.AlignVCenter } Fichas { bottomPadding: 10; opcoes: [[8, "8 s"], [12, "12 s"], [20, "20 s"]]; valor: aj.v.notif_segundos; onMudou: v => aj.muda("notif_segundos", v) }
        Liga { k: "notif_repete"; nome: "Não repetir a mesma coisa"; sub: "Espera um minuto e meio para avisar de novo" } }
    Rotulo { text: "No modo descanso" }
    Caixa { Txt { text: "Tamanho do aviso no relógio"; tam: 16; font.weight: Font.DemiBold; height: 38; verticalAlignment: Text.AlignVCenter }
        Fichas { bottomPadding: 10; opcoes: [["p", "Pequeno"], ["m", "Médio"], ["g", "Grande"]]; valor: aj.v.notif_descanso_tam || aj.v.notif_tam; onMudou: v => aj.muda("notif_descanso_tam", v) } }
    Caixa { Repeater { model: [["tudo", "Tudo", "Todo aviso aparece no relógio"], ["urgentes", "Câmera e urgentes", "O resto só soma na contagem"], ["nada", "Nada", "Só alarme e temporizador"]]; Lin { required property var modelData; marca: true; marcada: aj.v.notif_descanso === modelData[0]; nome: modelData[1]; sub: modelData[2]; onTocou: aj.muda("notif_descanso", modelData[0]) } } }
    Caixa { Liga { k: "notif_privado"; nome: "Esconder o texto das mensagens"; sub: "No descanso aparece só o nome do app" } }
    Rotulo { text: "Casa e apps" }
    Caixa { Liga { k: "notif_ha"; icone: "home"; cor: "#16835F"; nome: "Avisos da casa"; sub: "O que outros programas da casa mandarem" } Lin { icone: "apps"; cor: "#5F6B8A"; nome: "Escolher por app"; seta: true; onTocou: a.vai("notifapps") } } }
