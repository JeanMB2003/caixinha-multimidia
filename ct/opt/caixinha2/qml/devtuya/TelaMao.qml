import QtQuick
import ".."
import "../pecas"
Tela { id: t; titulo: "Adicionar à mão"; botao: "Guardar"; vale: !!nu.texto.trim() && !!ch.texto.trim()
    onConfirmou: { no.larga(); nu.larga(); ch.larga(); dv.esperaNovos(); dt.faz("amao", { nome: no.texto, id: nu.texto, chave: ch.texto }); ja.restart() }
    Timer { id: ja; interval: 2500; onTriggered: { if (dv.v.erro) { dv.antes = null; return } dv.antes = null; cx.aviso("Este aparelho já estava aqui"); dv.pagina = "lista" } }      // so a chave mudou: nao aparece ninguem novo
    Caixa { Column { width: parent.width; spacing: 8; topPadding: 10; bottomPadding: 12
        Txt { text: "Nome"; tam: 14; opacity: .85 } Campo { id: no; width: parent.width; dica: "Ex.: Luz da garagem"; maximo: 60 }
        Txt { topPadding: 4; text: "Número do aparelho"; tam: 14; opacity: .85 } Campo { id: nu; width: parent.width; maximo: 32; dica: "De 16 a 32 letras e números" }
        Txt { topPadding: 4; text: "Chave do aparelho"; tam: 14; opacity: .85 } Campo { id: ch; width: parent.width; maximo: 16; eco: TextInput.Password; dica: "16 letras, números ou sinais" } } } }
