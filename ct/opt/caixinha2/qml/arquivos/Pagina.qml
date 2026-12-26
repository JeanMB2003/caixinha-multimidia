import QtQuick
import ".."
import "../pecas"
import "../fotos" as Fo
// o app Arquivos: escolhe a pagina pelo lugar, e tem por cima o que serve a todas (colar, avisar, perguntar)
Item { id: a; property bool noFloat: false; readonly property real mg: width < 560 ? 14 : 22; readonly property string qual: arq.lugar === "inicio" ? "inicio" : arq.lugar === "armazem" || arq.lugar === "rede" ? arq.lugar : arq.lugar === "tipo:img" ? "fotos" : "pasta"
    readonly property string onde: arq.lugar; onOndeChanged: { dn.aberto = false; dq.aberto = false }
    onVisibleChanged: if (visible) arq.atualiza(); else dn.aberto = false
    Component.onCompleted: arq.atualiza()
    Item { id: area; x: a.mg; y: 8; width: a.width - 2 * a.mg; height: a.height - 8 - 32 - (col.visible ? 84 : 0)
        Entra { alvo: lp; ao: arq.lugar === "inicio" ? 0 : arq.lugar.split("/").length + (a.qual === "pasta" ? 1 : 0) }
        Loader { id: lp; anchors.fill: parent; sourceComponent: a.qual === "inicio" ? pi : a.qual === "armazem" ? pa : a.qual === "rede" ? pr : a.qual === "fotos" ? pf : pp } }
    Component { id: pi; Comeco { noFloat: a.noFloat; onNova: dn.pasta() } } Component { id: pa; Armazem { } } Component { id: pr; Rede { } } Component { id: pf; Fo.Galeria { onSaiu: arq.volta() } } Component { id: pp; Pasta { onNova: dn.pasta(); onRenomeia: f => dn.nome(f) } }
    Colar { id: col; x: a.mg; width: a.width - 2 * a.mg; y: a.height - 32 - height }
    // apagou: da para desfazer na hora
    Rectangle { id: ds; property string t; visible: opacity > 0; opacity: 0; Behavior on opacity { NumberAnimation { duration: 160 } } anchors.horizontalCenter: parent.horizontalCenter; y: a.height - 180; width: rd.width + 40; height: 52; radius: 26; color: "#F3EEFF"
        Row { id: rd; anchors.centerIn: parent; spacing: 20; Txt { text: ds.t; color: "#1C1033"; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } Txt { text: "Desfazer"; color: "#4A3ED0"; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter; MouseArea { anchors.fill: parent; anchors.margins: -16; onClicked: { ds.opacity = 0; arq.desfaz() } } } } Timer { id: td; interval: 6000; onTriggered: ds.opacity = 0 } }
    Connections { target: arq; function onPodeDesfazer(t) { ds.t = t; ds.opacity = 1; td.restart() } function onPergunta(n) { dq.quem = n; dq.aberto = true } }
    Dialogo { id: dn; property var f: null; function pasta() { f = null; titulo = "Nova pasta"; cn.texto = ""; aberto = true; cn.foca() } function nome(x) { f = x; titulo = "Renomear"; cn.texto = x.n; aberto = true; cn.foca() }
        function vai() { if (f ? arq.renomeia(f.p, cn.texto) : arq.novaPasta(cn.texto)) { cn.larga(); aberto = false } } onAbertoChanged: if (!aberto && cn.ativo) cn.larga()
        Campo { id: cn; width: parent.width; icone: dn.f ? "edit" : "folder"; dica: "Nome"; maximo: 120; onPronto: dn.vai() }
        pe: [BotaoTexto { texto: "Cancelar"; onTocou: dn.aberto = false }, BotaoTexto { texto: dn.f ? "Salvar" : "Criar"; destaque: true; onTocou: dn.vai() }] }
    Dialogo { id: dq; property string quem; titulo: "Já existe aqui"; Txt { width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; text: dq.quem + " já existe nesta pasta. Se trocar, o de agora vai para a lixeira." }
        pe: [BotaoTexto { texto: "Cancelar"; onTocou: dq.aberto = false }, BotaoTexto { texto: "Ficar com os dois"; onTocou: { dq.aberto = false; arq.cola("dois") } }, BotaoTexto { texto: "Trocar"; destaque: true; onTocou: { dq.aberto = false; arq.cola("troca") } }] } }
