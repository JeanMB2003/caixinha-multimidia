import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// primeira pagina do Arquivos: recentes, tipos, memoria e utilitarios
Item { id: p; signal nova(); property bool noFloat: false      // na central o nome do app ja esta no alto
    readonly property var i: arq.inicio
    Cabeca { id: cab; titulo: p.noFloat ? "Início" : "Arquivos"; volta: false; Redondo { icone: "create_new_folder"; tam: 46; onTocou: p.nova() } }
    Rola { y: cab.height; width: parent.width; height: parent.height - y; folga: 90
        Caixa { visible: (p.i.recentes || []).length > 0; Txt { text: "Recentes"; height: 36; verticalAlignment: Text.AlignVCenter; font.weight: Font.DemiBold }
            ListView { width: parent.width; height: 150; orientation: ListView.Horizontal; spacing: 12; clip: true; boundsBehavior: Flickable.StopAtBounds; model: p.i.recentes || []
                delegate: Item { id: r; required property var modelData; width: 146; height: 150; Miniatura { width: 146; height: 104; p: r.modelData.p; t: r.modelData.t; tempo: true } Txt { y: 110; width: 146; tam: 14; text: r.modelData.n; elide: Text.ElideMiddle } Txt { y: 129; tam: 12; opacity: .65; text: r.modelData.q } MouseArea { anchors.fill: parent; onClicked: raiz.abreArq(r.modelData.p) } } } }
        Caixa { Item { width: 1; height: 8 } Grid { id: gr; width: parent.width; columns: 4; rowSpacing: 12
            Repeater { model: [["image", "#E2557A", "Imagens", "tipo:img"], ["movie", "#8A5AF0", "Vídeos", "tipo:vid"], ["music_note", "#E8622C", "Áudio", "tipo:mus"], ["description", "#3C8DE0", "Documentos", "tipo:doc"], ["download", "#16A37A", "Downloads", "baixados"], ["install_desktop", "#0E8F7E", "Instalar", "tipo:app"], ["folder_zip", "#8C7355", "Compactados", "tipo:zip"], ["star", "#C99A1C", "Favoritos", "fixos"]]
                Item { id: q; required property var modelData; width: gr.width / 4; height: 96; Rectangle { width: 62; height: 62; radius: 31; color: q.modelData[1]; anchors.horizontalCenter: parent.horizontalCenter; scale: mq.pressed ? .92 : 1; Behavior on scale { NumberAnimation { duration: 110 } } Icone { anchors.centerIn: parent; text: q.modelData[0]; tam: 31 } }
                    Txt { y: 70; width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 14; text: q.modelData[2] } MouseArea { id: mq; anchors.fill: parent; onClicked: arq.vai(q.modelData[3]) } } } } Item { width: 1; height: 4 } }
        Caixa { Txt { text: "Armazenamento"; height: 36; verticalAlignment: Text.AlignVCenter; font.weight: Font.DemiBold }
            Repeater { model: p.i.discos || []
                Item { id: d; required property var modelData; width: parent.width; height: 78; Rectangle { width: 44; height: 44; radius: 22; y: 14; color: d.modelData.casa ? "#5B56D6" : "#8C7355"; Icone { anchors.centerIn: parent; text: d.modelData.casa ? "storage" : "usb"; tam: 23 } }
                    Txt { x: 58; y: 6; width: parent.width - 90; text: d.modelData.n; font.weight: Font.DemiBold } Rectangle { x: 58; y: 35; width: parent.width - 58; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, .15); Rectangle { width: parent.width * d.modelData.parte; height: 8; radius: 4; color: raiz.realce } }
                    Txt { x: 58; y: 48; tam: 13; opacity: .72; text: d.modelData.txt } MouseArea { anchors.fill: parent; onClicked: arq.vai(d.modelData.p) } } } }
        Caixa { Txt { text: "Utilitários"; height: 36; verticalAlignment: Text.AlignVCenter; font.weight: Font.DemiBold }
            Lin { risco: false; icone: "data_usage"; cor: "#0E8F7E"; nome: "Gerenciar armazenamento"; sub: "Ver o que ocupa espaço"; seta: true; onTocou: arq.vai("armazem") }
            Lin { icone: "swap_vert"; cor: "#3C8DE0"; nome: "Acesso pela rede (FTP)"; sub: !fp.e.porta ? "Usar pelo computador ou celular" : !fp.e.ligado ? "Desligado" : (fp.e.quem || []).length ? "Ligado, em uso agora" : "Ligado"; seta: true; onTocou: arq.vai("rede") }
            Lin { icone: "delete"; cor: "#6B6485"; nome: "Lixeira"; sub: arq.lixo ? arq.lixo + (arq.lixo === 1 ? " item" : " itens") : "Vazia"; seta: true; onTocou: arq.vai("lixeira") } } }
    Campo { id: bs; width: Math.min(470, parent.width - 20); height: 56; radius: 28; anchors.horizontalCenter: parent.horizontalCenter; y: raiz.teclado ? 80 : parent.height - 62; icone: "search"; dica: "Buscar nos arquivos"; color: Qt.lighter(raiz.painel, 1.35); border.width: ativo ? 2 : 1; border.color: ativo ? raiz.realce : Qt.rgba(1, 1, 1, .2)
        onPronto: s => { if (s.trim()) { arq.vai("busca:" + s.trim()); texto = "" } } } }
