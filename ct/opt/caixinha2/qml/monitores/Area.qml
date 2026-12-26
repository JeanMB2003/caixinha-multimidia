import QtQuick
import "monitores.js" as Mon
// um monitor alem da Caixinha: a mesma Tela.qml, ligada a casa. Aqui fica so o caminho ate ela: o que e de todas as telas quem responde e a casa
Tela { id: raiz; segundo: true
    property var eu                // este monitor, em mon.mesa
    property var janelaQt          // a janela do sistema (Segunda.qml)
    property var tela              // a saida que os apps enxergam
    readonly property string nome: eu.id
    chave: eu.edid || eu.id || "?"
    semInicio: descansa.aberto
    readonly property bool vazio: !inicioItem.model.count && !mexendo      // sem nada no inicio daqui, fica o relogio grande
    readonly property var mons: casa.mons
    readonly property var janelas: casa.janelas; readonly property int versao: casa.versao; readonly property int foco: casa.foco; readonly property int andando: casa.andando
    readonly property color realce: casa.realce; readonly property color sobreRealce: casa.sobreRealce; readonly property color painel: casa.painel; readonly property color barraCor: casa.barraCor
    readonly property string hora: casa.hora; readonly property var agora: casa.agora; readonly property string dia: casa.dia
    readonly property int lixo: casa.lixo; readonly property color letra: casa.letra; readonly property var letraDe: casa.letraDe; readonly property int densidade: casa.densidade
    readonly property var aparelhos: casa.aparelhos; readonly property var apps: casa.apps
    readonly property var soltas: casa.soltas; readonly property var vivas: casa.vivas      // a mesma contagem de imagens ao vivo. O papel animado daqui e o do Segunda.qml; atras dos paineis fica a cor lisa
    readonly property var menuJan: casa.menuJan
    readonly property real kronosY: height
    function escreveEm(c) { casa.campo = c }      // aqui se escreve pelo teclado do PC
    function pergunta(t, x, b, f) { confirma.abre(t, x, b, f) }
    function tocaAparelho(id) { casa.tocaAparelho(id) }
    function tocaClipe(e) { casa.tocaClipe(e) }
    function app(id) { return casa.app(id) }
    function simples(s) { return casa.simples(s) }
    function acha(id) { return casa.acha(id) }
    function uidDe(id) { return casa.uidDe(id) }
    function identDe(u) { return casa.identDe(u) }
    function nomeApp(id) { return casa.nomeApp(id) }
    function nomeDe(u) { return casa.nomeDe(u) }
    function doSistema(id) { return casa.doSistema(id) }
    function arquivoDa(id) { return casa.arquivoDa(id) }
    function janelaDe(id) { return casa.janelaDe(id) }
    function janelasDe(id) { return casa.janelasDe(id) }
    function noOutro(id) { return casa.mons.length > 1 && !estaAqui(id) }
    function aberto(id) { return estaAqui(id) && casa.aberto(id) }
    function visivel(id) { return vejo(id) }
    function avisa(t) { casa.avisa(t) }
    function esvaziaLixo() { casa.esvaziaLixo() }
    function fecha(u) { casa.fecha(u) }
    function forcaFechar(id) { casa.forcaFechar(id) }
    function podeLa(id) { return casa.podeLa(id) }
    function ehSolta(u) { return casa.ehSolta(u) }
    function pidDe(u) { return casa.pidDe(u) }
    function viraJanela(u) { casa.viraJanela(u) }
    function devolveFoco() { casa.devolveFoco() }
    function soltaPip(c) { casa.soltaPip(c) }
    function guarda(id) { if (visivel(id)) casa.minimiza(casa.uidDe(id)) }
    function largaCampo() { casa.campoLa = null }      // clicou em outra janela: o que se digita vai para ela
    // pedido aqui abre aqui: os Ajustes numa janela deste monitor, ja na pagina
    function abreAjustes(p) { fechaPaineis(); ajustesPag = p; abreSolto("ajustes") }
    function infoDe(id) { appInfo = id; abreAjustes("app") }
    function abreArq(p) { casa.pediu = raiz; arq.abre(p); casa.pediu = null }
    function abreAviso(a) { abreCamera(a.cam); if (a.inicio) momentoCam = { cam: a.cam, t: a.inicio, id: a.evento || "" } }
    function abreCamera(c) { var i = cx.cameras.findIndex(x => x.id === c); if (i >= 0) camera = i; mostra("cameras", "cheia") }
    // o que o teclado do PC escreve com a gaveta daqui aberta
    function tecla(t) { if (!gavetaItem.digitando) { gavetaItem.campo = "busca"; gavetaItem.digitando = true } gavetaItem.letra(t) }
    function especial(q) { if (q === Qt.Key_Backspace) gavetaItem.apaga(); else if (gavetaItem.pasta) gavetaItem.fechaPasta(); else if (gavetaItem.busca.trim() && gavetaItem.vis.length) gavetaItem.abrir(gavetaItem.vis[0]); else gaveta = false }
    // Esc: fecha o que estiver aberto daqui. Falso = nada aberto, a caixinha cuida
    function escapa() { var i = inicioItem; if (confirma.aberta) confirma.aberta = false; else if (menu.aberto) menu.aberto = false; else if (gaveta || mais) fechaPaineis(); else if (cameraCheia) cameraCheia = false; else if (passeio.aberto) passeio.aberto = false; else if (fotoItem.aberta) fotoItem.fecha(); else if (tomada && casa.videoVivo && casa.videoVivo.cheia && casa.foco === casa.uidDe("video")) casa.videoVivo.cheia = false; else if (menuApp.aberto) menuApp.aberto = false; else if (i.persItem.aberta) i.persItem.aberta = false; else if (i.galeriaItem.aberta) i.galeriaItem.aberta = false; else if (i.pastaItem.aberta) i.pastaItem.fecha(); else if (i.organizando) i.organiza(false); else if (i.editando) i.editando = false; else if (i.marcados.length) i.marcados = []; else return false
        return true }
    // para as paginas da propria caixinha abertas aqui (Copia.qml): montadas por dentro desta tela, para "raiz" ser este monitor
    readonly property Component pagina: Component { Loader { property var quem: null; readonly property bool pronta: status === Loader.Ready; asynchronous: true
        onLoaded: { if (item.hasOwnProperty("ident")) item.ident = quem.ident; if (item.hasOwnProperty("jan")) item.jan = quem; quem.pronto = true } } }
    // estes a pagina tambem escreve: andam juntos com os da casa
    readonly property var juntos: ["camera", "momentoCam", "ajustesPag", "appInfo", "relogioAba", "levado"]
    property int camera: 0; property var momentoCam: null; property string ajustesPag: ""; property string appInfo: ""; property int relogioAba: -1; property string levado: ""
    property bool junta: false
    function igual(k) { if (junta && casa[k] !== raiz[k]) casa[k] = raiz[k] }
    onCameraChanged: igual("camera"); onMomentoCamChanged: igual("momentoCam"); onAjustesPagChanged: igual("ajustesPag"); onAppInfoChanged: igual("appInfo"); onRelogioAbaChanged: igual("relogioAba"); onLevadoChanged: igual("levado")
    function puxa(k) { if (raiz[k] !== casa[k]) raiz[k] = casa[k] }
    Component.onCompleted: { for (var k of juntos) puxa(k); junta = true }
    Connections { target: raiz.casa; function onCameraChanged() { raiz.puxa("camera") } function onMomentoCamChanged() { raiz.puxa("momentoCam") } function onAjustesPagChanged() { raiz.puxa("ajustesPag") } function onAppInfoChanged() { raiz.puxa("appInfo") } function onRelogioAbaChanged() { raiz.puxa("relogioAba") } function onLevadoChanged() { raiz.puxa("levado") } }
}
