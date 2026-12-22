import QtQuick
import ".."
import "../pecas"
// acesso pela rede (FTP): as mesmas pastas do Arquivos, vistas de um computador ou celular da casa
Item { id: p; readonly property var e: fp.e; function m(o) { fp.muda(JSON.stringify(o)) }
    onVisibleChanged: fp.vendo(visible); Component.onCompleted: fp.vendo(visible); Component.onDestruction: fp.vendo(false)
    Cabeca { id: cab; titulo: "Acesso pela rede"; sub: "FTP: mexa nos arquivos da caixinha pelo computador ou celular"; onVoltou: arq.volta() }
    Rola { y: cab.height; width: parent.width; height: parent.height - y; folga: 60
        Caixa { visible: !p.e.porta; Txt { width: parent.width; height: 60; verticalAlignment: Text.AlignVCenter; opacity: .75; text: "Falando com o serviço…" } }
        Caixa { visible: !!p.e.porta
            Lin { icone: "swap_vert"; cor: "#16A37A"; nome: "FTP"; sub: p.e.erro || (!p.e.ligado ? "Desligado" : (p.e.quem || []).length ? (p.e.quem.length === 1 ? "1 aparelho usando" : p.e.quem.length + " aparelhos usando") : "Ligado, ninguém usando"); Chave { valor: !!p.e.ligado; onMudou: v => p.m({ ligado: v }) } }
            Repeater { model: p.e.quem || []; Lin { required property var modelData; icone: "computer"; nome: modelData.ip; sub: modelData.fazendo } } }
        Caixa { visible: !!p.e.porta; Lin { icone: "dns"; cor: "#3C8DE0"; nome: (p.e.ip || "") + (p.e.porta ? " : " + p.e.porta : ""); sub: "Endereço e porta" }
            Lin { icone: "person"; cor: "#8A5AF0"; nome: p.e.usuario || ""; sub: "Usuário" }
            Lin { icone: "key"; cor: "#C2571A"; nome: fp.senha || (p.e.tem_senha ? "Senha guardada" : "Sem senha ainda"); sub: fp.senha ? "Anote agora: ela some ao sair desta página" : "Só dá para ver na hora em que é criada"
                BotaoTexto { height: 42; texto: "Criar nova"; onTocou: raiz.pergunta("Criar outra senha?", "Quem usa a senha antiga vai precisar da nova.", "Criar", () => p.m({ nova_senha: true })) } } }
        Rotulo { visible: !!p.e.porta; text: "Pastas" }
        Caixa { visible: !!p.e.porta; Repeater { model: fp.pastas; Lin { id: l; required property string modelData; readonly property string v: (p.e.pastas || {})[modelData] || ""; icone: "folder"; cor: "#E0A526"; nome: modelData; sub: v === "rw" ? "Ler e gravar" : v === "r" ? "Só ler" : "Não aparece"; toca: true; onTocou: arq.vai(fp.onde(modelData))
            Row { spacing: 6; Repeater { model: [["", "block"], ["r", "visibility"], ["rw", "edit"]]; Redondo { required property var modelData; tam: 42; icone: modelData[1]; destaque: l.v === modelData[0]; onTocou: { var q = {}; q[l.modelData] = modelData[0]; p.m({ pastas: q }) } } } } } } }
        Rotulo { visible: !!p.e.porta; text: "Segurança" }
        Caixa { visible: !!p.e.porta
            Lin { icone: "lock"; cor: "#0E8F7E"; nome: "Conexão protegida"; sub: "No programa, escolha FTP com TLS explícito"; Chave { valor: !!p.e.seguro; onMudou: v => p.m({ seguro: v }) } }
            Lin { icone: "home"; cor: "#5B56D6"; nome: "Só dentro de casa"; sub: "Recusa quem vem da internet"; Chave { valor: !!p.e.so_casa; onMudou: v => p.m({ so_casa: v }) } }
            Lin { icone: "bedtime"; cor: "#3949AB"; nome: "Desligar sozinho"; sub: "Depois de 1 hora sem uso"; Chave { valor: !!p.e.dorme; onMudou: v => p.m({ dorme: v }) } } } } }
