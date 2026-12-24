import QtQuick
import ".."
import "../pecas"
// posicao da camera: nova ou velha. O numero e o lugar dela na memoria da camera; tocar num numero faz a camera ir ate la
Tela { id: f; readonly property var a: dv.ap; property var p: null; property bool salvou: false; property bool apagando: false; property bool deLa: false; property string n
    readonly property bool velha: !!(p && p.id); readonly property var viva: (velha && (a.posicoes || []).find(x => x.id === p.id)) || ({}); readonly property string numero: viva.n || ""; readonly property bool semLugar: velha && !numero
    readonly property bool ocupada: !!a.salvando; readonly property int quantas: (a.posicoes || []).length; readonly property bool peloNumero: velha || deLa
    readonly property string gravada: velha ? JSON.stringify([viva.n, viva.nome, viva.apelidos, viva.confere]) : ""
    titulo: velha ? p.nome || "" : "Nova posição"; sub: velha ? "Posição da câmera" : ""
    botao: ocupada ? "Um instante…" : velha ? "Guardar" : "Guardar posição"; vale: !!no.texto.trim() && !ocupada && (peloNumero ? !!n || semLugar : !!a.ligado); onConfirmou: guarda()
    Component.onCompleted: { p = dv.pos || {}; no.texto = p.nome || ""; ap.texto = (p.apelidos || []).join(", "); n = p.n || "" }
    onNumeroChanged: if (velha) n = numero
    onOcupadaChanged: if (!ocupada && apagando) { apagando = false; if (!dv.v.erro) Qt.callLater(() => acaba("Posição apagada")) }
    onQuantasChanged: if (salvou) Qt.callLater(acaba)
    onGravadaChanged: if (salvou && velha) Qt.callLater(acaba)
    function acaba(t) { if (dv.pagina === "posicao") { cx.aviso(t || "Guardado"); dv.pagina = "ap" } }
    function guarda() { no.larga(); ap.larga(); const m = { ref: a.ref, quer: peloNumero ? "guarda" : "salva", nome: no.texto, apelidos: ap.texto }; if (peloNumero) m.v = n; if (velha) m.id = p.id; salvou = true; dt.faz("ponto", m); if (velha) fecha.restart() }
    Timer { id: fecha; interval: 700; onTriggered: if (f.salvou && !dv.v.erro) f.acaba() }      // guardou sem mudar nada: a lista fica igual

    LadoCam { id: lc; a: f.a; alto: f.a.gira ? 178 : 0
        Girar { id: gi; visible: !!f.a.gira; a: f.a; anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter }
        Txt { visible: gi.visible; x: gi.width + 18; width: parent.width - x; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; tam: 15; opacity: .85; text: !f.a.ligado ? "Acordando a câmera…" : f.velha ? "Gire só se quiser mudar o lugar. Segure uma seta; ao soltar, ela para." : "Gire até o lugar certo. Segure uma seta; ao soltar, ela para." } }
    Recado { visible: f.velha && !!f.viva.confere && !f.ocupada; icone: "place"; titulo: "É o lugar certo?"; texto: "Gire para outro lado, abra “Usar uma que já está na câmera” e toque no número " + f.numero + ". Se ela não voltar para cá, escolha outro número e guarde."; botao: "É o lugar certo"; onTocou: dt.faz("ponto", { ref: f.a.ref, quer: "certo", id: f.p.id }) }
    Recado { visible: f.semLugar && !f.ocupada; tom: "#E5534B"; icone: "wrong_location"; titulo: "Esta posição está sem lugar"; texto: "Gire a câmera até onde quer e salve. Ou escolha uma que já está na câmera." }
    Caixa { Column { width: parent.width; spacing: 8; topPadding: 10; bottomPadding: 12
        Txt { text: "Nome"; tam: 14; opacity: .85 } Campo { id: no; width: parent.width; maximo: 40; dica: "Ex.: Portão" }
        Txt { topPadding: 4; text: "Outros jeitos de falar, separados por vírgula"; tam: 14; opacity: .85 } Campo { id: ap; width: parent.width; maximo: 120; dica: "Ex.: entrada, frente" } } }
    Caixa {
        Duas { visible: f.velha; icone: "my_location"; cor: "#3b86dc"; nome: f.semLugar ? "Salvar o lugar de agora" : "Trocar pelo lugar de agora"; sub: "Gire antes. O nome continua o mesmo"; pergunta: "Toque de novo"; enabled: !!f.a.ligado && !f.ocupada; opacity: enabled ? 1 : .5; onConfirmou: dt.faz("ponto", { ref: f.a.ref, quer: "troca", id: f.p.id }) }
        Lin { icone: "playlist_add"; nome: "Usar uma que já está na câmera"; sub: f.peloNumero && f.n ? "Escolhida: número " + f.n : "Se você já salvou posições nela"; seta: true; onTocou: nu.aberta = true }
        Lin { visible: !f.velha && f.deLa; icone: "undo"; nome: "Usar o lugar de agora"; sub: "Voltar a guardar o que ela está vendo"; toca: true; onTocou: { f.deLa = false; f.n = "" } }
        Duas { visible: f.velha && !f.semLugar; icone: "delete"; cor: "#B5443C"; nome: "Apagar esta posição"; sub: "Sai da lista e da câmera. Não mexa na lista do app da Tuya"; pergunta: "Toque de novo"; enabled: !!f.a.ligado && !f.ocupada; opacity: enabled ? 1 : .5; onConfirmou: { f.apagando = true; dt.faz("ponto", { ref: f.a.ref, quer: "apaga", v: f.numero }) } }
        // esta na camera, mas pode nao ter nome aqui
        Duas { visible: !f.velha && f.deLa && !!f.n; readonly property var dona: (f.a.posicoes || []).find(x => x.n === f.n) || ({}); icone: "delete"; cor: "#B5443C"; nome: "Apagar a número " + f.n + " da câmera"; sub: dona.nome ? "“" + dona.nome + "” sai da lista também. Não mexa na lista do app da Tuya" : "Não mexa na lista do app da Tuya"; pergunta: "Toque de novo"; enabled: !!f.a.ligado && !f.ocupada; opacity: enabled ? 1 : .5; onConfirmou: { f.apagando = true; dt.faz("ponto", { ref: f.a.ref, quer: "apaga", v: f.n }) } }
        Duas { visible: f.velha; icone: "playlist_remove"; nome: "Tirar só da lista"; sub: f.semLugar ? "" : "Na câmera ela continua salva"; pergunta: "Toque de novo"; onConfirmou: { dt.faz("ponto", { ref: f.a.ref, quer: "esquece", id: f.p.id }); f.acaba("Tirada da lista") } } }
    Folha { id: nu; titulo: "Já salvas na câmera"
        Txt { width: parent.width; wrapMode: Text.Wrap; tam: 15; opacity: .85; text: f.a.ligado ? "Toque num número: a câmera vai até ele." : "Esperando a câmera responder…" }
        Fichas { enabled: !!f.a.ligado; opacity: enabled ? 1 : .5; opcoes: Array.from({ length: Math.max(12, parseInt(f.n) || 0) }, (_, i) => [String(i + 1), String(i + 1)]); valor: f.n; onMudou: v => { f.n = v; f.deLa = true; dt.faz("ponto", { ref: f.a.ref, quer: "vai", v: v }) } }
        BotaoTexto { width: parent.width; destaque: enabled; texto: "Usar esta"; enabled: !!f.n; opacity: enabled ? 1 : .6; onTocou: nu.aberta = false } } }
