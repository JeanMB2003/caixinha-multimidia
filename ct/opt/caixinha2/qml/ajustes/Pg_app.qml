import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
// informacoes de um app: raiz.appInfo diz qual
Column { id: pg; spacing: 12
    readonly property string app: raiz.appInfo
    readonly property var a: raiz.app(app)
    readonly property bool vivo: { raiz.versao; return raiz.acha(app) >= 0 }
    readonly property bool nosso: raiz.doSistema(app)
    readonly property bool preso: pgm.e.id === app ? !!pgm.e.trancado : true
    onAppChanged: Qt.callLater(() => pgm.le(app)); Component.onCompleted: pgm.le(app)
    function sai() { ajustesSolto.aberto = false }
    Puxa { cada: 2000; f: () => pgm.mede(pg.vivo && !pg.nosso ? raiz.pidDe(raiz.uidDe(pg.app)) : 0) }
    Caixa { Item { width: parent.width; height: 92
        Bolinha { ident: pg.app; tam: 64; x: 2; anchors.verticalCenter: parent.verticalCenter }
        Column { x: 82; width: parent.width - 86; anchors.verticalCenter: parent.verticalCenter
            Txt { width: parent.width; text: pg.a ? pg.a.nome : "App desinstalado"; tam: 21; font.weight: Font.DemiBold }
            Txt { width: parent.width; tam: 13; opacity: .75; text: !pg.a ? "" : pgm.tirando === pg.app ? "Desinstalando…" : pg.vivo ? "Aberto agora" : "Fechado" } } } }
    Row { visible: !!pg.a; width: parent.width; spacing: 8; readonly property int n: (pg.vivo && !pg.nosso ? 1 : 0) + (pg.preso ? 0 : 1) + 1; readonly property real larg: (width - (n - 1) * 8) / n
        BotaoTexto { width: parent.larg; icone: "open_in_new"; texto: "Abrir"; destaque: true; onTocou: { pg.sai(); raiz.mostra(pg.app, "cheia") } }
        BotaoTexto { visible: pg.vivo && !pg.nosso; width: parent.larg; icone: "close"; texto: "Fechar"; onTocou: raiz.fecha(raiz.uidDe(pg.app)) }
        BotaoTexto { visible: !pg.preso; width: parent.larg; icone: "delete"; texto: "Desinstalar"; onTocou: { var i = pg.app; raiz.pergunta("Desinstalar " + pg.a.nome + "?", "O app sai da caixinha. Dá para instalar de novo pela Loja.", "Desinstalar", () => pgm.desinstala(i)) } } }
    Caixa { visible: !!pg.a
        Lin { icone: "push_pin"; cor: "#2563D9"; nome: "Fixado na barra"; Chave { valor: barra.fixos.indexOf(pg.app) >= 0; onMudou: v => barra.fixa(pg.app, v) } }
        Lin { icone: "add_to_home_screen"; cor: "#0E7D5C"; nome: "Pôr na tela inicial"; seta: true; onTocou: { pg.sai(); acoes.faz("poe_no_inicio", pg.app) } } }
    Rotulo { visible: usoc.visible; text: "Uso agora" }
    Caixa { id: usoc; visible: pg.vivo && !pg.nosso && !!pgm.uso.mem; Lin { nome: "Memória"; Txt { text: pgm.uso.mem || ""; tam: 16 } } Lin { nome: "Processador"; Txt { text: pgm.uso.cpu || ""; tam: 16 } } }
    Rotulo { visible: !!pg.a; text: "Sobre" }
    Caixa { visible: !!pg.a
        Lin { visible: pg.preso; icone: "lock"; cor: "#5F6B8A"; nome: "App do sistema"; sub: "Faz parte da caixinha, não dá para desinstalar" }
        Repeater { model: [["Veio de", "origem"], ["Versão", "versao"], ["Ocupa", "tamanho"], ["Instalado em", "data"], ["Pacote", "pacote"]]
            Lin { required property var modelData; visible: pgm.e.id === pg.app && !!pgm.e[modelData[1]] && !(pg.preso && modelData[1] === "origem"); nome: modelData[0]; Txt { text: pgm.e[modelData[1]] || ""; tam: 14; opacity: .85; width: Math.min(implicitWidth, 270); elide: Text.ElideMiddle } } } } }
