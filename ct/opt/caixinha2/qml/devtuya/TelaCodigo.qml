import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// o codigo da conta: para trazer aparelhos novos, ou para substituir um
Tela { id: t; readonly property bool troca: dv.pagina === "troca"; titulo: troca ? "Substituir aparelho" : "Adicionar aparelho"; sub: troca ? "No lugar de: " + T.nomeInteiro(dv.ap) : "Passo 1 de 4"; botao: dv.v.erro ? (/venceu/.test(dv.v.erro) ? "Pedir outro QR" : "Tentar de novo") : troca ? "Mostrar o QR" : "Continuar"; vale: co.texto.trim().length > 3; onConfirmou: pede()
    function pede() { co.larga(); dv.codigo = co.texto.trim(); dv.comeca(troca ? { codigo: dv.codigo, lugar: dv.qual } : { codigo: dv.codigo }) }
    Passos { feito: 1 }
    Rectangle { width: parent.width; height: c.height + 32; radius: 22; color: Qt.rgba(1, 1, 1, .08)
        Column { id: c; x: 16; y: 16; width: parent.width - 32; spacing: 14
            Txt { width: parent.width; text: t.troca ? "Antes, pareie o novo no celular" : "No celular, pegue o seu código"; tam: 18; font.weight: Font.DemiBold; wrapMode: Text.Wrap }
            Repeater { model: t.troca ? ["Pareie o aparelho novo no app Tuya ou Smart Life, na conta de sempre", "No app, toque em Eu e depois na engrenagem", "Em Conta e segurança, copie o Código de usuário"] : ["Abra o app Tuya ou Smart Life", "Toque em Eu e depois na engrenagem", "Entre em Conta e segurança", "Copie o Código de usuário"]
                Item { required property string modelData; required property int index; width: parent.width; height: Math.max(30, tx.height)
                    Rectangle { width: 30; height: 30; radius: 15; color: raiz.realce; Txt { anchors.centerIn: parent; text: index + 1; tam: 15; font.weight: Font.DemiBold; color: raiz.sobreRealce } }
                    Txt { id: tx; x: 42; width: parent.width - 42; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; text: modelData } } }
            Column { width: parent.width; spacing: 6; Txt { text: "Código de usuário"; tam: 14; opacity: .85 } Campo { id: co; width: parent.width; dica: "Digite aqui"; maximo: 20; texto: dv.codigo; onPronto: if (t.vale) t.pede() } } } }
    Caixa {
        Lin { visible: t.troca; icone: "favorite"; cor: "#2FA866"; nome: "Nada se perde"; sub: "Nome, cômodo, Meu deck e pedidos por voz continuam iguais" }
        Lin { visible: !t.troca; icone: "lock"; cor: "#2FA866"; nome: "Fica tudo dentro de casa"; sub: "A internet só entra agora, para achar os aparelhos" }
        Lin { visible: !t.troca; icone: "edit"; nome: "Adicionar à mão"; sub: "Para quem já tem os dados do aparelho"; seta: true; onTocou: dv.ir("mao") } } }
