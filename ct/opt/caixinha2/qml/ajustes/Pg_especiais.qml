import QtQuick
import ".."
import "../pecas"
// o que nem todo mundo usa: a telinha e o app do PC, a Caixinha Web, o FTP e o SSH
Column { id: p; spacing: 12
    onVisibleChanged: { fp.vendo(String(p), visible, false); if (visible) { web.le(); ssh.le() } } Component.onCompleted: { fp.vendo(String(p), visible, false); web.le(); ssh.le() } Component.onDestruction: fp.vendo(String(p), false, false)
    Puxa { cada: 5000; f: () => web.le() }
    Puxa { cada: 3000; f: () => ssh.le() }
    component Endereco: Item { id: en; property string porta; property string ip; width: parent ? parent.width : 400; height: 58
        Column { x: 48; anchors.verticalCenter: parent.verticalCenter; Txt { text: "Endereço"; tam: 13; opacity: .75 } Txt { text: en.ip ? en.ip + ":" + en.porta : "Sem rede"; tam: 19; font.weight: Font.DemiBold } } }
    Caixa { Lin { objectName: "l:aparelhos"; icone: "devices"; cor: "#5A4BC0"; nome: "Telinha e PC"; sub: a.sub("aparelhos"); seta: true; onTocou: a.vai("aparelhos") } }
    Caixa { visible: !!web.e.tem
        Lin { objectName: "l:web"; icone: "language"; cor: "#2F7FD6"; nome: "Caixinha Web"
            sub: web.e.indo ? (web.e.quer ? "Ligando…" : "Desligando…") : web.e.ligada ? "Ligada. Abre no navegador do computador ou do celular" : "Desligada. Continua assim se a Caixinha reiniciar"
            // sem a permissao no sistema, so mostra: chave que nao faz nada engana
            Chave { id: cw; visible: !!web.e.pode; enabled: !web.e.indo; valor: web.e.indo ? !!web.e.quer : !!web.e.ligada
                onMudou: v => { if (v) return web.liga(true); pediu = -1
                    raiz.pergunta("Desligar a Caixinha Web?", "A página fecha no computador e no celular que estiverem usando. A Caixinha, a telinha, o app do Windows e a Alexa continuam funcionando.", "Desligar", () => web.liga(false)) } } }
        Endereco { visible: !!web.e.ligada && !web.e.indo; ip: web.e.ip || ""; porta: web.e.porta || "" } }
    Caixa { Lin { objectName: "l:ftp"; icone: "swap_vert"; cor: "#16A37A"; nome: "FTP"; sub: fp.e.erro || (!fp.e.porta ? "Falando com o serviço…" : fp.e.ligado ? "Ligado. Os arquivos da Caixinha abrem no computador" : "Desligado. Nenhum programa abre os arquivos por FTP")
            Chave { enabled: !!fp.e.porta; valor: !!fp.e.ligado; onMudou: v => fp.muda(JSON.stringify({ ligado: v })) } }
        Endereco { visible: !!fp.e.ligado; ip: fp.e.ip || ""; porta: fp.e.porta || "" }
        Lin { nome: "Usuário, senha e pastas"; sub: "A mesma página do app Arquivos"; seta: true; onTocou: a.vai("ftp") } }
    Caixa { visible: !!ssh.e.tem
        Lin { objectName: "l:ssh"; icone: "terminal"; cor: "#5F6B8A"; nome: "SSH"
            sub: !ssh.e.bloqueado ? "Liberado. O app do Windows pode entrar quando precisar" : ssh.e.outras ? "Bloqueado para o app do Windows" : "Bloqueado. Nenhum computador entra, nem o app do Windows"
            Chave { enabled: !ssh.e.indo; valor: !ssh.e.bloqueado
                onMudou: v => { if (v || !ssh.e.uso.length) return ssh.bloqueia(!v); pediu = -1
                    raiz.pergunta("Bloquear o SSH?", (ssh.e.uso.length > 1 ? ssh.e.uso.map(x => x.nome).join(" e ") + " estão usando agora e as ligações caem." : ssh.e.uso[0].nome + " está usando agora e a ligação cai.") + " O que o app do Windows faz por SSH para até você liberar de novo.", "Bloquear", () => ssh.bloqueia(true)) } } }
        Item { visible: !ssh.e.bloqueado && ssh.e.uso.length > 0; width: parent ? parent.width : 400; height: 36 + usos.count * 22
            Column { x: 48; anchors.verticalCenter: parent.verticalCenter; Txt { text: "Usando agora"; tam: 13; opacity: .75 }
                Repeater { id: usos; model: ssh.e.uso; Txt { required property var modelData; text: modelData.nome + (modelData.ate ? ", até " + Qt.formatTime(new Date(modelData.ate * 1000), "HH:mm") : ""); tam: 17; font.weight: Font.DemiBold } } } } } }
