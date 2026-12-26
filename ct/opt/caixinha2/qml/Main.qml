import QtQuick
import QtQuick.Window
import QtWayland.Compositor
import QtWayland.Compositor.XdgShell
import "relogio"
import "barras"
import "abrir"
import "avisos"
import "central"
import "casa"
import "ajustes" as Aj
import "Papel.js" as Papel
import "dividir"
import "cameras" as Cam
import "flut"
import "bandeja" as Bj
import "guardados" as Gd
import "arquivos" as Ar
import "fotos" as Fo
import "vivo/Vivo.js" as Vivo
import "logo"
import "modomusica"
import "monitores" as Mo
import "monitores/monitores.js" as Mon
import "pesquisa" as Pq
import "pecas/MenuLugar.js" as Lugar

WaylandCompositor {
    id: comp
    property alias janela: win
    // as pecas da tela da Caixinha (monitores/Tela.qml), pelo nome: quem esta por fora dela as encontra aqui
    readonly property var inicioItem: raiz.inicioItem; readonly property var gavetaItem: raiz.gavetaItem; readonly property var barra: raiz.barraItem; readonly property var miniaturas: raiz.miniaturas
    readonly property var abertura: raiz.abertura; readonly property var voo: raiz.voo; readonly property var arrasto: raiz.arrasto; readonly property var zonas: raiz.zonas; readonly property var destinos: raiz.destinos; readonly property var menuApp: raiz.menuApp
    readonly property var escolhe: raiz.escolhe; readonly property var encaixe: raiz.encaixe; readonly property var pux: raiz.pux; readonly property var menu: raiz.menu; readonly property var pilula: raiz.pilula
    readonly property var fotoItem: raiz.fotoItem; readonly property var passeio: raiz.passeio; readonly property var confirma: raiz.confirma; readonly property var ponteiro: raiz.ponteiro
    socketName: cx.soquete
    WaylandOutput {
        id: saida
        sizeFollowsWindow: false; scaleFactor: raiz.densidade; manufacturer: "Caixinha"; model: "HDMI"
        availableGeometry: Qt.rect(0, 0, raiz.width, raiz.areaH)
        window: Window {
            id: win
            property Item raizItem: raiz
            property Item ponteiroItem: raiz.ponteiroItem
            visible: true; visibility: Window.FullScreen; color: "black"; title: "Caixinha 2.0"
            Mo.Tela {
                id: raiz; casa: raiz
                prende1: ajustesSolto.aberto; tapada: descanso.cobre || modoMus.cobre; recua: central || ajustesSolto.aberto || logoItem.cobre || modoMus.quer; paraAlto: modoMus.quer || trocaItem.aberta
                readonly property int densidade: 2
                readonly property var tela: saida
                readonly property bool virada: cx.giro % 180 !== 0          // o desenho esta girado em relacao ao monitor
                readonly property bool deitada: win.width > 0 && (win.width > win.height) !== virada      // 1280 x 720
                readonly property int longo: Math.round(1280 * 100 / Math.max(60, Math.min(130, (aj.v.tela_escala || {})[deitada ? "deitada" : "pe"] || 100)) / 32) * 32      // a mesma conta do giro.py
                width: deitada ? longo : longo * 9 / 16; height: deitada ? longo * 9 / 16 : longo; anchors.centerIn: parent; rotation: cx.giro
                scale: Math.min((virada ? win.height : win.width) / width, (virada ? win.width : win.height) / height)
                onLongoChanged: Qt.callLater(cabe)
                onPaisagemChanged: cabe()
                function cabe() { cortina.cobre(); gaveta = false; central = false; mais = false; bandeja = false; guardados = false; teclado = false
                    var s = Object.assign({}, soltas); for (var k in s) { var g = s[k]; if (monsAntes.length > 1 && Mon.monitorDe(monsAntes, g).id !== monsAntes[0].id) continue
                        var w = Math.min(g.w, width - 20), h = Math.min(g.h, height - 90); s[k] = Object.assign({}, g, { w: w, h: h, x: Math.max(0, Math.min(width - w, g.x)), y: Math.max(0, Math.min(height - 84 - h, g.y)), max: null }) } soltas = s; versao++ }
                clip: true
                // copias do que vem do Python: ler direto de la converte a lista inteira a cada leitura, e isso engasgava a tela
                readonly property var aparelhos: wd.aparelhos
                readonly property var apps: cx.apps
                readonly property var appPorId: { var m = {}; for (var x of apps) if (!m[x.id]) m[x.id] = x; return m }
                // -- tema
                property color realce: cx.cores.realce || "#F998D2"
                property color sobreRealce: cx.cores.sobreRealce || "#3D1230"
                property color painel: cx.cores.painel || "#2A1020"
                property color barraCor: cx.cores.barra || "#1B0A14"
                readonly property var letraDe: Papel.decide(cx.cores.luzes, width, height, est.c.fonte_auto ? "auto" : est.c.fonte_cor)
                readonly property color letra: letraDe.preta ? "#121214" : "white"      // letras soltas da tela inicial
                // -- papel de parede vivo (pasta vivo): o relogio dele so anda com o papel a vista
                readonly property var vivo: est.c.vivo !== false && !cx.cores.noturno && cx.cores.papel ? Vivo.de(est.c.papel) : null
                readonly property string vivoArq: !vivo ? "" : est.c.papel === "azul" ? Qt.resolvedUrl("../papel/azul.jpg") : "file:///opt/multimidia/papeis/" + est.c.papel + ".jpg"
                property int vivoN: 0; property real vivoT: 20; property real vivoV: 1; property int vivoS: 1
                // vai e volta sem parar entre 0 e 40 minutos, mudando de sentido aos poucos: a conta nunca perde a precisao
                // parado durante qualquer animacao (senao o vidro dos paineis se refaz no meio dela); depois volta a andar devagar
                readonly property alias rota: rotaItem      // um app indo para outro monitor
                readonly property bool animando: rotaItem.ativa || telas.some(t => t.movendo) || !!andando || ajustesSolto.passa || !!ajustesSolto.troca || (ajustesSolto.v > 0 && ajustesSolto.v < 1)
                onAnimandoChanged: if (animando) vivoV = 0
                FrameAnimation { running: raiz.vivoN > 0 && !raiz.animando; onTriggered: { var d = Math.min(.05, frameTime); if (raiz.vivoT > 2400) raiz.vivoS = -1; else if (raiz.vivoT < 15) raiz.vivoS = 1
                    raiz.vivoV += (raiz.vivoS * [.5, 1, 1.9][est.c.vivo_vel === undefined ? 1 : est.c.vivo_vel] - raiz.vivoV) * Math.min(1, d * .8); raiz.vivoT += d * raiz.vivoV } }
                // -- hora
                property string hora; property string dia; property date agora: new Date()
                Timer { interval: 1000; repeat: true; running: true; triggeredOnStart: true; onTriggered: { var d = new Date(); raiz.agora = d; raiz.hora = Qt.formatTime(d, "HH:mm")
                    raiz.dia = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"][d.getDay()] + ", " + d.getDate() + " de " + ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"][d.getMonth()] } }
                property int seq: 0
                property int versao: 0
                property var tops: ({})
                property var espera: ({})       // app -> onde a janela dele deve nascer
                property var campoUso: null;      // o Campo.qml para quem o teclado esta aberto: sumiu ele, recolhe
                onGuardadosChanged: if (guardados) { gaveta = false; central = false; mais = false; bandeja = false; ajustesSolto.aberto = false }
                property string daBandeja: ""     // app aberto por ela: a janelinha nasce no canto, em cima da setinha
                onBandejaChanged: if (bandeja) { guardados = false; gaveta = false; central = false; mais = false; ajustesSolto.aberto = false }
                property int camera: 0
                readonly property bool buscando: (gaveta && gavetaItem.digitando) || !!campo || !!gavetaLa
                property var campo: null       // quem recebe o que for digitado, quando e a propria caixinha (galeria)
                property Item campoLa: null      // caixa de texto em uso no segundo monitor (Campo.qml)
                function escreveEm(c) { campo = c; teclado = !!c }
                onTecladoChanged: { if (!teclado) campoUso = null; if (!teclado && campo) campo.digitando = false }
                onVersaoChanged: anota()
                ListModel { id: lista }
                readonly property var janelas: lista
                // menus e listas que os apps abrem por cima da janela
                property var pops: ({})
                ListModel { id: listaPops }
                readonly property var menusApps: listaPops
                function popPai(x) { for (var k in pops) if (pops[k].s === x.p.parentXdgSurface) return pops[k]; return null }
                function popRaiz(x) { var q; while ((q = popPai(x))) x = q; return x.p.parentXdgSurface }
                function popPos(x, lim) { if (!x || !x.s || !x.p) return { x: 0, y: 0 }; var q = popPai(x), g = x.s.windowGeometry || Qt.rect(0, 0, 0, 0); return Lugar.lugar(x.p, g.width ? g : x.p.positionerSize, q ? popPos(q, lim) : { x: 0, y: 0 }, lim) }      // lim: a tela, visto da janela do app
                function popNasce(p, s) { var u = ++seq; pops[u] = { p: p, s: s }; popCabe(pops[u], p.positionerSize); listaPops.append({ uid: u }) }
                // menu maior que o lugar dele: pede ao app que o faca menor, e ele poe a rolagem. Pedido antes de aparecer, ja nasce certo
                function popCabe(x, tam) { var r = popRaiz(x), j = null; for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.topo && w.topo.surface === r) j = w } if (!j || !tam.width) return
                    var l = limiteDe(j, x), w1 = Math.min(tam.width, l.width - 8), h1 = Math.min(tam.height, l.height - 8); if (w1 === tam.width && h1 === tam.height || w1 < 60 || h1 < 60 || x.pediu === w1 + "x" + h1) return; x.pediu = w1 + "x" + h1
                    var q = popPai(x), a = q ? popPos(q, l) : { x: 0, y: 0 }, o = Lugar.lugar(x.p, Qt.size(w1, h1), a, l); x.p.sendConfigure(Qt.rect(o.x - a.x, o.y - a.y, w1, h1)) }
                function popSome(u) { for (var i = 0; i < listaPops.count; i++) if (listaPops.get(i).uid === u) { listaPops.remove(i); break } delete pops[u] }
                onCentralChanged: if (central) { bandeja = false; guardados = false }

                property var vivas: ({})          // quantas imagens ao vivo de cada camera estao a vista (Video.qml)
                property Item sobMouse: null      // botao embaixo do mouse (passa.cpp)
                readonly property var paginas: ["relogio", "cameras", "casa", "links", "ajustes", "arquivos", "lixeira", "video", "musicas", "fotos", "monitor", "devquiron", "trackpad"]      // paginas da propria caixinha
                readonly property var atravessam: ["cameras", "casa", "ajustes", "relogio", "links", "lixeira", "musicas", "monitor", "arquivos", "fotos", "video"]      // paginas que tambem abrem no segundo monitor
                function passa(id) { return atravessam.indexOf(id) >= 0 }
                function podeLa(id) { return cx.temJanela(id) || passa(id) }
                function arquivoDa(id) { return Qt.resolvedUrl(({ cameras: "cameras/Pagina.qml", relogio: "Relogio.qml", casa: "casa/Cheia.qml", links: "links/Pagina.qml", ajustes: "ajustes/Cheio.qml", arquivos: "arquivos/Pagina.qml", lixeira: "lixeira/Pagina.qml", video: "video/Pagina.qml", musicas: "musica/Pagina.qml", fotos: "fotos/Pagina.qml", monitor: "monitor/Pagina.qml", devquiron: "devquiron/Pagina.qml", trackpad: "trackpad/Pagina.qml" })[id] || "Falta.qml") }
                property var videoVivo: null; property var videoEra: null      // o player que existe agora, e onde ele estava ao mudar de monitor
                property string levado: ""      // pagina dos Ajustes que estava aberta, ao mudar de monitor
                function guarda(id) { if (visivel(id)) minimiza(uidDe(id)) }
                function app(id) { return appPorId[id] || null }
                function simples(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase() }
                function acha(id) { for (var i = 0; i < lista.count; i++) if (lista.get(i).ident === id) return i; return -1 }
                property string appInfo: ""        // app da pagina "Informacoes do app"
                function doSistema(id) { return !cx.temJanela(id) }     // telas da propria caixinha: nunca fecham, so saem da tela
                // telas da caixinha minimizadas continuam na barra, ate a pessoa tirar (fecha): por dentro elas nunca encerram
                property var naBarra: ({}); property string recolhe: ""
                function anota() { for (var i = 0; i < lista.count; i++) { var j = lista.get(i); if (!j.interno) continue; if (visivel(j.ident)) { if (recolhe !== j.ident) naBarra[j.ident] = true } else if (recolhe === j.ident) recolhe = "" } }
                function aberto(id) { var i = acha(id); return i >= 0 && (!lista.get(i).interno || visivel(id) || !!naBarra[id]) }
                function visivel(id) { var i = acha(id); if (i < 0) return false; var u = lista.get(i).uid; return telas.some(t => t.tem(u)) || ehSolta(u) }
                function identDe(u) { for (var i = 0; i < lista.count; i++) if (lista.get(i).uid === u) return lista.get(i).ident; return "" }
                function nomeApp(id) { var x = app(id); return x ? x.nome : "" }
                function nomeDe(u) { var x = app(identDe(u)); return x ? x.nome : identDe(u) }
                function nova(ident, interno, t, chave1) { var u = ++seq; mora[u] = chave1 || "caixinha"; if (t) { tops[u] = t; tops = tops } lista.append({ uid: u, ident: ident, interno: interno }); return u }
                property var chegando: []       // abrindo minimizados: ja tem lugar na barra, girando
                function jaChegou(id) { if (chegando.indexOf(id) >= 0) { chegando = chegando.filter(x => x !== id); versao++ } }
                function chegaMais(id) { chegando = chegando.concat([id]); versao++; demora.restart() }
                Timer { id: demora; interval: 25000; onTriggered: { if (raiz.chegando.length) raiz.avisa("O app demorou para abrir"); for (var c of raiz.chegando) delete raiz.destino[c]; raiz.chegando = []; raiz.versao++ } }
                // -- apps soltos em janela: uid -> {x, y, w, h, on, z, max}. E o par que foi guardado junto
                property var soltas: ({})
                property int foco: 0
                onFocoChanged: campoLa = null
                property int altoZ: 0
                function janelasDe(id) { var l = []; for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.ident === id && !w.saindo) l.push(w) } return l }
                function janelaDe(id) { var l = janelasDe(id).filter(w => w.pronto && w.miolo.width > 0); return l[0] || null }
                function ehSolta(u) { return !!soltas[u] && soltas[u].on }
                function mexeSolta(u, d) { var s = Object.assign({}, soltas); s[u] = Object.assign({}, s[u], d); for (var k of ["x", "y", "w", "h"]) s[u][k] = Math.round(s[u][k] / 2) * 2; soltas = s }   // par = pixel inteiro na tela: sem fresta
                function traz(u) { var d = donoDe(u); if (d.atras[u]) { var t = Object.assign({}, d.atras); delete t[u]; d.atras = t } foco = u; if (soltas[u].z !== altoZ || !altoZ) mexeSolta(u, { z: ++altoZ }) }
                function viraJanela(u) { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.uid === u && w.naTela) w.vira() } }
                // aberto pela bandeja: tocar fora guarda, como na central. Arrastou ou mudou o tamanho: vira janela solta comum
                property int flutU: 0
                function aumenta(u) { if (soltas[u] && soltas[u].tela) return; viraJanela(u); var g = soltas[u]; if (g.max) mexeSolta(u, Object.assign({}, g.max, { max: null })); else { var m = monDe(u); mexeSolta(u, { max: g.max || { x: g.x, y: g.y, w: g.w, h: g.h }, x: m.x, y: m.y, w: m.w, h: m.h - 84 }) } traz(u) }
                // -- encaixar a janela solta em 21:9, 16:9... Mexeu nela, a proporcao deixa de valer: por isso ela guarda onde a deixou (dele)
                function propDe(u) { var g = soltas[u], p = g && !g.max && !g.tela ? g.prop : null; return p && ["x", "y", "w", "h"].every(k => Math.abs(p.dele[k] - g[k]) < 3) ? p : null }
                function encaixeDe(u, r) { var g = soltas[u], d = donoDe(u), j = janelasDe(identDe(u)).find(w => w.uid === u), p = propDe(u), n = g ? null : d.nasce(identDe(u))
                    var base = p ? p.antes : g ? g.max || g.tela || g : { x: n.x + d.dx, y: n.y + d.dy, w: n.w, h: n.h }; if (g && !d) return null
                    var a = Mon.proporcao(ehSolta(u) ? monDe(u) : d.meu, base, r, j ? j.minW : 330, j ? j.minH : 300); return a ? { a: a, base: { x: base.x, y: base.y, w: base.w, h: base.h } } : null }
                function proporcao(u, nome) { var q = Mon.PROPS.find(x => x[0] === nome), p = propDe(u); if (!q || !identDe(u) || (soltas[u] && soltas[u].tela)) return false
                    if (p && p.nome === nome) { viraJanela(u); mexeSolta(u, Object.assign({}, p.antes, { prop: null })); traz(u); return true }      // tocar na acesa: volta como era
                    var e = encaixeDe(u, q[1]); if (!e) { avisa(nome + " não cabe neste monitor"); return false }
                    if (flutU === u) flutU = 0; if (ehSolta(u)) viraJanela(u); else donoDe(u).solta(u); mexeSolta(u, Object.assign({}, e.a, { max: null, prop: { nome: nome, antes: e.base, dele: e.a } })); traz(u); return true }
                function desprende(u) { viraJanela(u); if (soltas[u]) { var s = Object.assign({}, soltas); delete s[u]; soltas = s } }
                function uidDe(id) { var i = acha(id); return i < 0 ? 0 : lista.get(i).uid }
                // -- as telas: a Caixinha primeiro e, depois, uma por monitor ligado (monitores/Segunda.qml entra e sai desta lista). Tudo em pontos da caixinha, que fica em 0,0; as outras, onde estiverem na mesa
                property var telas: [raiz]
                readonly property var outras: telas.slice(1)
                property int noPonteiro: 0       // em qual tela esta a setinha do mouse
                readonly property QtObject segunda: (telas[noPonteiro] && noPonteiro ? telas[noPonteiro] : telas[1] || { janelaQt: null }).janelaQt || null      // para o nativo.cpp: a janela, fora a da Caixinha, onde o mouse esta
                onNoPonteiroChanged: telas.forEach((t, i) => { if (i !== noPonteiro) t.ponteiroItem.visible = false })
                readonly property var mons: { var l = mon.mesa.mons, c = { id: win.screen ? win.screen.name : "", chave: "caixinha", nome: "Monitor 1", x: 0, y: 0, w: width, h: height, n: 0 }, eu = Mon.mon(l, c.id), r = [c]; if (!eu) return r; c.nome = eu.nome || c.nome
                    telas.forEach((t, i) => { var o = i ? Mon.mon(l, t.nome) : null; if (o && o !== eu && o.ligado !== false) r.push({ id: o.id, chave: o.edid || o.id, nome: o.nome || "Monitor " + (i + 1), x: o.x - eu.x, y: o.y - eu.y, w: o.w, h: o.h, n: i }) }); r.forEach(m => { if (r.some(k => k !== m && k.nome === m.nome)) m.nome1 = m.nome + " " + (m.n + 1) }); r.forEach(m => { if (m.nome1) m.nome = m.nome1 }); return r }      // dois iguais: com o numero, como em Ajustes
                property var mora: ({})          // uid -> chave da tela onde ele esta, ou ficou guardado
                property var destino: ({})       // app que ainda vai abrir -> chave da tela que o pediu
                function telaDaChave(c) { for (var t of telas) if (t.chave === c) return t; return raiz }
                function telaDoMon(m) { return telas[m.n] || raiz }
                function donoDe(u) { for (var t of telas) if (t.tem(u)) return t; return soltas[u] ? telaDoMon(monDe(u)) : telaDaChave(mora[u]) }
                function largaDasOutras(u, fica) { for (var t of telas) { if (t === fica) continue; if (t.tem(u)) t.tiraDaTela(u); if (t.par.indexOf(u) >= 0) t.par = [] } }
                function soEstaGaveta(t) { for (var o of telas) if (o !== t) { o.gaveta = false; o.mais = false } }
                function soEstaFoto(t) { for (var o of telas) if (o !== t) { o.passeio.aberto = false; o.fotoItem.aberta = false } }
                function entraTela(t) { if (telas.indexOf(t) >= 0) return; t.num = telas.length; telas = telas.concat([t]); var q = sairam[t.chave]; if (!q) return; delete sairam[t.chave]
                    soltas = Mon.devolve(q, mons, soltas); t.refaz(q.t); versao++ }
                // o monitor saiu: guarda o que estava nele e traz tudo para a Caixinha. Voltou o mesmo: volta o que ninguem mexeu enquanto isso, como no Windows
                function saiTela(t) { var i = telas.indexOf(t); if (i < 1) return; var antes = mons, m = antes.find(x => x.n === i), q = t.retrato(), daqui = {}; for (var w of [q.a, q.b].concat(q.par)) if (w) daqui[w] = true
                    var s = {}; for (var k in soltas) s[k] = soltas[k]
                    if (alvoEnc && alvoEnc.m.n === i) alvoEnc = null; if (andando && soltas[andando] && m && monDe(andando) === m) andando = 0
                    noPonteiro = 0; menuJanela.larga(t); segurando = true; telas = telas.filter(x => x !== t); telas.forEach((x, n) => x.num = n)
                    for (var u in mora) if (mora[u] === t.chave) mora[u] = "caixinha"
                    var ficou = {}; for (k in s) ficou[k] = Mon.remonta(antes, mons, s[k]); sairam[t.chave] = Object.assign(m ? Mon.lembra(antes, m, s, ficou) : { js: {} }, { t: q }); soltas = ficou; monsAntes = mons; segurando = false; if (dividida) cobreSoltas(); versao++ }
                property var sairam: ({}); property bool segurando: false; property var monsAntes: []
                // a mesa mudou de arrumacao, tamanho ou orientacao: as janelas soltas acompanham o monitor delas
                onMonsChanged: { if (segurando) return; var a = monsAntes; monsAntes = mons; if (a.length < 2 || a.length !== mons.length) return; var s = {}; for (var k in soltas) { s[k] = Mon.remonta(a, mons, soltas[k]) } soltas = s; versao++ }
                property int andando: 0      // janela que o mouse ou o dedo esta levando agora
                function interna(u) { for (var i = 0; i < lista.count; i++) if (lista.get(i).uid === u) return lista.get(i).interno; return true }
                function monsDe(u) { return mons.length > 1 && (!interna(u) || passa(identDe(u))) ? mons : [mons[0]] }
                function monDe(u) { return soltas[u] ? Mon.monitorDe(monsDe(u), soltas[u]) : mons[0] }
                property real puxou: 0      // janela que enchia o monitor, arrastada: ver Mon.desenche
                // soltar uma janela na beirada divide a tela ou a enche, igual em todos os monitores (Mon.beira). A previa e a de Zonas.qml; onde os monitores se encostam a janela atravessa
                property var alvoEnc: null
                onAndandoChanged: { empurrao = 0; livreEm = ({}) }
                // levando uma janela, a emenda segura a seta e mostra a metade; so forcando ela passa. livreEm: os monitores onde ela ja entrou nesta vez
                readonly property int resiste: 220; property real empurrao: 0; property var livreEm: ({})
                property var emEspera: null
                Timer { id: espEnc; interval: 180; onTriggered: { var e = raiz.emEspera; if (e && raiz.andando === e.u) raiz.previaEnc(e.u, e.z, e.q) } }
                function mira(u, q) { var n = q ? Mon.monitorEm(monsDe(u), q.x, q.y) : null, dentro = n && q.x >= n.x + 60 && q.x < n.x + n.w - 60 && q.y >= n.y + 60 && q.y < n.y + n.h - 60
                    if (n) { if (dentro) { livreEm = ({}); empurrao = 0 } livreEm[n.id] = true }
                    var veio = n && Object.keys(livreEm).some(k => k !== n.id), z = n ? Mon.beira(monsDe(u), q.x, q.y) : null, v = alvoEnc, mesma = z && v && v.u === u && v.lado === z.lado && v.m.id === z.m.id; if (!z || !z.emenda || !veio || mesma) { espEnc.stop(); emEspera = null }
                    if (!z) { if (v) alvoEnc = null; return } if (mesma) return
                    if (z.emenda && veio) { if (v) alvoEnc = null; var ja = !!emEspera && emEspera.z.lado === z.lado; emEspera = { u: u, z: z, q: q }; if (!ja) espEnc.restart(); return }
                    previaEnc(u, z, q) }
                function previaEnc(u, z, q) { alvoEnc = { u: u, lado: z.lado, m: z.m, px: q.x - z.m.x, py: q.y - z.m.y } }
                function leva(u, x, y, px, q) { mira(u, q); var o = soltas[u]; if (o.max && monsDe(u).length > 1 && px !== undefined) { if (Math.abs(x - o.x) + Math.abs(y - o.y) < 10) return; var d = Mon.desenche(o, px); puxou = d.dx; mexeSolta(u, { w: d.w, h: d.h, max: null }) }
                    x += puxou; var g = Mon.prendeMesa(monsDe(u), Object.assign({}, soltas[u], { x: x, y: y })); mexeSolta(u, { x: g.x, y: g.y, max: null }) }
                function largou(u) { espEnc.stop(); emEspera = null; var z = alvoEnc; alvoEnc = null; andando = 0; puxou = 0; if (z && z.u === u && ehSolta(u)) { return telaDoMon(z.m).poe(u, z.lado) } if (monsDe(u).length > 1 && ehSolta(u)) { var g = Mon.assenta(mons, soltas[u]); mexeSolta(u, { w: g.w, h: g.h, y: g.y }); inteira(u); versao++ } }
                function inteira(u) { if (mons.length > 1 && ehSolta(u) && interna(u)) { var g = Mon.inteira(mons, soltas[u]); mexeSolta(u, { x: g.x, y: g.y, w: g.w, h: g.h }) } }      // pagina da caixinha nao fica metade em cada um
                function cena(p, chao) { var q = (chao || raiz).mapFromItem(null, p.x, p.y); return chao ? Qt.point(q.x + chao.dx, q.y + chao.dy) : q }      // ponto da cena (toques) em pontos da mesa
                function ponto(i, x, y, chao) { var p = i.mapToItem(chao || raiz, x, y); return chao ? Qt.point(p.x + chao.dx, p.y + chao.dy) : p }      // chao: o desenho do segundo monitor
                // a tela onde o menu do app nasce, vista da janela dele
                // dividindo, o menu fica na metade do app dele: nao passa por baixo da divisoria nem por cima do outro app. Solto, ate a barra
                function limiteDe(j, x) { var m = mons[0]; if (!j.solto && j.t.dividida) return Qt.rect(0, 0, j.larg, j.meta)
                    if (!j.solto) m = j.t.meu; else if (mons.length > 1 && x) { var q = x, r; while ((r = popPai(q))) q = r; var a = q.p.anchorRect; m = Mon.monitorEm(mons, j.x + a.x + a.width / 2, j.y + j.titulo + a.y + a.height / 2) || monDe(j.uid) }
                    var d = telaDoMon(m); return Qt.rect(m.x - j.x, m.y - j.y - j.titulo, m.w, m.h - (j.solto && d && d.docaVista ? 82 : 0)) }
                // menu do app: mandar para outro monitor, ou abrir nele. n: lugar em telas
                function mandaPara(id, n) { var t = telas[n], u = uidDe(id); if (!t) return; if (u && !visivel(id)) t.trazMinimizado(id); t.traz1(id, u && soltas[u] && soltas[u].on ? "janela" : "cheia") }
                function noOutro(id) { return mons.length > 1 && !estaAqui(id) }      // aberto, mas nao aqui: a barra daqui nao mostra
                function centroDe(u, id) { return saiDe && saiDe.us.indexOf(u) >= 0 ? saiDe.p : donoDe(u).centroNaMesa(id) }
                property var saiDe: null; onSaiDeChanged: if (saiDe) saiDeFim.restart(); Timer { id: saiDeFim; interval: 520; onTriggered: raiz.saiDe = null }      // o par largado com o dedo cresce dali, nao da barra
                function guardaSoltas(t) { var s = Object.assign({}, soltas); for (var k in s) if (s[k].on && donoDe(+k) === t) s[k] = Object.assign({}, s[k], { on: false }); soltas = s; versao++ }
                readonly property var gavetaLa: outras.find(t => t.gaveta) || null
                // para o nativo.cpp: onde o mouse fica. [x, y, fora da Caixinha?, e o retangulo desse monitor]
                function ondePonteiro(ax, ay, x, y) { var m = Mon.monitorEm(mons, x, y)
                    if (!m) { var c = Mon.monitorEm(mons, ax, ay) || mons[0], r = Mon.ponteiro(mons, c.id, x - c.x, y - c.y); m = Mon.mon(mons, r.mon); x = r.x + m.x; y = r.y + m.y }
                    var de = andando && !livreEm[m.id] && monsDe(andando).length > 1 ? Mon.monitorEm(mons, ax, ay) : null
                    if (de && de !== m) { var d = x < de.x || x >= de.x + de.w ? Math.abs(x - ax) : Math.abs(y - ay); if (empurrao + d < resiste) { empurrao += d; m = de; x = Math.max(m.x, Math.min(m.x + m.w - 1, x)); y = Math.max(m.y, Math.min(m.y + m.h - 1, y)) } else livreEm[m.id] = true }
                    noPonteiro = m.n
                    return [x, y, m !== mons[0], m.x, m.y, m.w, m.h] }
                // por qual monitor o mouse do PC entra: o que fica mais para fora daquele lado
                function beirada(lado) { var m = mons[0]; for (var n of mons) if (lado === "direita" ? n.x < m.x : lado === "esquerda" ? n.x + n.w > m.x + m.w : lado === "cima" ? n.y + n.h > m.y + m.h : n.y < m.y) m = n; return [m.x, m.y, m.w, m.h] }
                // -- por cima dos apps
                readonly property bool sobreposto: gaveta || central || mais || bandeja || guardados || trocaItem.aberta || !!clipe.ev || fotoItem.aberta || passeio.aberto || confirma.aberta || menuApp.aberto || ajustesSolto.aberto || pesqSolta.aberta
                readonly property real kronosY: kronos.aberto ? kronos.parent.height - kronos.height : height
                function devolveFoco() { var f = reps.count && foco ? janelaDe(identDe(foco)) : null; if (f && f.naTela && f.sup) { f.foca(); return } for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.naTela && w.sup) { w.foca(); return } } }
                property var momentoCam: null     // { cam, t, id }: a tela de cameras vai para essa hora (cameras/Momento.qml)
                function abreAviso(a) { abreCamera(a.cam); if (a.inicio) momentoCam = { cam: a.cam, t: a.inicio, id: a.evento || "" } }
                function abreCamera(c) { var i = cx.cameras.findIndex(x => x.id === c); if (i >= 0) camera = i; mostra("cameras", "cheia") }
                function soltaPip(c) { pip.abre(c); if (uidDe("cameras")) tira(uidDe("cameras")) }
                function atalho(n, v) { if (n) acoes.faz(n, v) }                                   // teclas: atalhos.cpp
                function escapa() { if (menuJanela.aberto) menuJanela.aberto = false; else if (outras.some(t => t.escapa())) return; else if (modoMus.quer) modoMus.sai(); else if (buscaMus.aberta) buscaMus.fecha(); else if (pesqSolta.aberta) pesqSolta.fecha(); else if (trocaItem.aberta) trocaItem.fecha(); else if (confirma.aberta) confirma.aberta = false; else if (clipe.ev) clipe.fecha(); else if (passeio.aberto) passeio.aberto = false; else if (fotoItem.aberta) { if (fotoItem.info) fotoItem.info = false; else fotoItem.fecha() } else if (cameraCheia) cameraCheia = false; else if (menuApp.aberto) menuApp.aberto = false; else if (menu.aberto) menu.aberto = false; else if (ajustesSolto.aberto) ajustesSolto.aberto = false; else if (inicioItem.organizando) inicioItem.organiza(false); else if (inicioItem.marcados.length && !gaveta && !central && !mais && !bandeja && !guardados) inicioItem.marcados = []; else { gaveta = false; central = false; mais = false; bandeja = false; guardados = false } }
                function avisa(t) { toast.mostra(t) }
                function tocaClipe(e) { clipe.abre(e) }
                readonly property int lixo: arq.lixo
                function esvaziaLixo() { if (!arq.lixo) return avisa("A lixeira já está vazia"); pergunta("Esvaziar a lixeira?", (arq.lixo === 1 ? "1 item será apagado" : arq.lixo + " itens serão apagados") + " de vez. Não dá para recuperar depois.", "Esvaziar", () => arq.esvazia()) }
                // as fotos que passam para o lado: as da pasta aberta, as recentes ou todas
                function vizinhas(p) { for (var l of [arq.itens, arq.inicio.recentes]) if (l.some(f => f.p === p)) return l; return gd.w.fotos.concat(gd.w.capturas).map(x => ({ p: x, n: x.split("/").pop(), t: "img", g: "", q: "" })) }
                // abrir pelo Arquivos ou por fora: cada tipo no app dele, no monitor onde se tocou (Area.qml, abreArq)
                property var pediu: null
                function abreArq(p) { arq.abre(p) }
                function quemPediu() { return pediu || raiz }
                Connections { target: arq; function onAviso(t) { raiz.avisa(t) } function onPedeFoto(p) { raiz.quemPediu().fotoItem.abre(p, raiz.vizinhas(p)) } function onPedeVideo(p) { vid.abre(p); raiz.quemPediu().mostra("video", "cheia") } function onPedeMusica(p) { ms.tocaArquivo(p); raiz.quemPediu().mostra("musicas", "cheia") } }
                Connections { target: ms; function onAviso(t) { raiz.avisa(t) } }
                function pergunta(t, x, b, f) { confirma.abre(t, x, b, f) }
                function tocaAparelho(id) { var a = raiz.aparelhos[id]; if (!a) return; if (a.pergunta) confirma.abre(a.nome, "Agora: " + a.estado.toLowerCase() + ". Quer mesmo acionar?", "Acionar", () => wd.toca(id)); else wd.toca(id) }
                function some(u) { for (var i = 0; i < lista.count; i++) if (lista.get(i).uid === u) { lista.remove(i); break } delete tops[u]; desprende(u); for (var t of telas) { if (t.tem(u)) t.tiraDaTela(u); if (t.par.indexOf(u) >= 0) t.par = [] } delete mora[u]; versao++ }
                function fecha(u) {
                    if (identDe(u) === "ajustes" && ajustesSolto.cheio) ajustesSolto.cheio.limpaBusca()
                    for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (!w || w.uid !== u) continue
                        if (w.interno) { delete naBarra[w.ident]; if (visivel(w.ident)) { recolhe = w.ident; tira(u) } else versao++ } else { var n = pidDe(u); w.topo.toplevel.sendClose(); if (n) forca.fila.push([Date.now() + 2000, u, n, w.ident]); forca.start() } } }
                function pidDe(u) { var t = tops[u]; return t && t.surface && t.surface.surface && t.surface.surface.client ? t.surface.surface.client.processId : 0 }
                // nao fechou, ou so escondeu a janela : encerra o programa, a nao ser que ele esteja na bandeja. Se ele tem outra janela aberta, deixa
                Timer { id: forca; property var fila: []; interval: 400; repeat: true; running: false; onTriggered: { var h = Date.now(), sobra = []; for (var f of fila) { if (f[0] > h) { sobra.push(f); continue } var outra = false; for (var k in raiz.tops) if (+k !== +f[1] && raiz.pidDe(k) === f[2]) outra = true; if (!outra && !bj.temIcone(f[3])) cx.mata(f[2]) } fila = sobra; if (!sobra.length) stop() } }
                function forcaFechar(id) { var t = tops[uidDe(id)]; if (!t) return fecha(uidDe(id)); if (t.surface.surface) cx.mata(t.surface.surface.client.processId); avisa(app(id).nome + " foi forçado a parar") }
                function chegou(t, s) {
                    if (nativos.espera(t.appId || "")) return nativos.recebe(t, s)
                    if (bw.espera(t.appId || "")) return bw.recebe(t, s)
                    if (t.parentToplevel) { }      // caixas de dialogo tambem viram janela cheia neste prototipo
                    var id = cx.appDaJanela(t.appId || ""); jaChegou(id)
                    var onde = espera[id] || "cheia", c = destino[id] || "caixinha", d = telaDaChave(c); delete espera[id]; delete destino[id]
                    d.recebe(id, nova(id, false, { toplevel: t, surface: s }, d.chave), onde) }
                function tecla(t) { if (gavetaLa) return gavetaLa.tecla(t); if (campo) return campo.letra(t); if (gaveta) { if (!gavetaItem.digitando) { gavetaItem.campo = "busca"; gavetaItem.digitando = true } gavetaItem.letra(t); return }
                    cx.digita(t) }
                function especial(q) { if (gavetaLa) return gavetaLa.especial(q); if (campo) { if (q === Qt.Key_Backspace) campo.apaga(); else campo.pronto(); return }
                    if (gaveta && gavetaItem.digitando) { if (q === Qt.Key_Backspace) gavetaItem.apaga(); else { teclado = false; gavetaItem.fechaPasta() } return }
                    cx.especial(q) }

                Fundo { z: -1; anchors.fill: parent; letras: true; para: (!raiz.livre && !abertura.indo) || descanso.cobre || modoMus.cobre }
                Repeater { id: reps; model: lista; Janela { z: lugar === "janela" ? ident === "trackpad" ? 4.1 : 3.2 + Math.min(.8, raiz.soltas[uid].z * .0005) : naTela ? comMenu ? 2.1 : t.trocando && lugar === "cima" ? 2.05 : 2 : 1 } }

                MouseArea { z: 3.1; anchors.fill: parent; visible: !!raiz.flutU && raiz.ehSolta(raiz.flutU); onPressed: { var u = raiz.flutU; raiz.flutU = 0; raiz.minimiza(u) } }
                Bj.Bandeja { id: bandejaItem; z: 6.5 }
                Gd.Painel { id: painelGuardados; z: 6.5 }
                Flutuante { id: casaSolta; z: 4.2 }
                Rota { id: rotaItem }
                Central { id: centralItem; z: 6 }
                property string ajustesPag: ""      // pagina para abrir nos Ajustes em tela cheia
                property var assistentePede: null   // { parte, central, ajustes }: onde abrir o app Assistente de voz
                Aj.Solto { id: ajustesSolto; z: 6.2 }
                Teclado { id: tecladoItem; z: fotoItem.aberta ? 9.5 : 8; width: 704; x: (raiz.width - width) / 2; height: 374; readonly property real lugar: raiz.height - (raiz.docaVista ? 84 : 8) - height; y: raiz.teclado ? lugar : raiz.height + 10; visible: y < raiz.height + 5; Behavior on y { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } onLetra: t => raiz.tecla(t); onEspecial: q => raiz.especial(q) }

                // app no dedo, previa da metade, menu do app
                MenuJanela { id: menuJanela; z: 9 }
                readonly property alias menuJan: menuJanela
                readonly property var reps1: reps

                Rectangle { id: toast; function mostra(t) { tt.text = t; opacity = 1; ts.restart() } z: 10; opacity: 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 180 } } y: 40; width: Math.min(660, tt.implicitWidth + 48); height: 54; radius: 27; anchors.horizontalCenter: parent.horizontalCenter; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .15)
                    Txt { id: tt; anchors.centerIn: parent; width: Math.min(implicitWidth, 612); tam: 17 } Timer { id: ts; interval: 3200; onTriggered: toast.opacity = 0 } }
                Acoes { }
                Aparece { id: aparece; z: 8.5 }
                Cam.Pip { id: pip; z: 7.8 }
                BuscaMus { id: buscaMus; z: 7.9 }
                Pq.Solta { id: pesqSolta; z: 7.9 } Pq.Buscador { id: bw }
                ModoMusica { id: modoMus; z: 8.2 }
                TrocaApp { id: trocaItem; z: 9.7 }
                Nativos { id: nativos }
                Connections { target: ft; function onPedePasseio() { if (JSON.parse(ft.dias).length) passeio.abre([].concat.apply([], JSON.parse(ft.dias).map(d => d.l))); else esperaFotos.restart() } } Timer { id: esperaFotos; interval: 1500; onTriggered: { var l = [].concat.apply([], JSON.parse(ft.dias).map(d => d.l)); if (l.length) passeio.abre(l); else raiz.avisa("Nenhuma foto na caixinha") } }      // por cima de tudo: fechar volta para onde estava
                Clipe { id: clipe; z: 9.6 }
                Codigo { z: 10.5 }
                ModoTela { z: 12.5 }
                // virou a tela ou mudou a escala: cobre enquanto tudo acha o lugar novo
                Rectangle { id: cortina; z: 12; anchors.fill: parent; color: raiz.painel; opacity: 0; visible: opacity > 0
                    function cobre() { abreCortina.stop(); opacity = 1; abreCortina.start() }
                    SequentialAnimation { id: abreCortina; PauseAnimation { duration: 420 } NumberAnimation { target: cortina; property: "opacity"; to: 0; duration: 220 } } }
                property int relogioAba: -1      // aba do Relogio pedida de fora
                Tocando { z: 10.2; anchors.fill: parent }
                Descanso { id: descanso; z: 9.9; anchors.fill: parent }
                Binding { target: descansa; property: "impedido"; value: raiz.visivel("cameras") || pip.aberta || !!clipe.ev || fotoItem.aberta || passeio.aberto || raiz.outras.some(t => t.vendoFoto) || inicioItem.ocupado || inicioItem.organizando || inicioItem.galeriaItem.aberta || inicioItem.persItem.aberta }
                RespostaVoz { z: 10.95; anchors.fill: parent }
                Kronos { id: kronos; z: 11; width: raiz.width }
                // dentro da tela ja girada: liga deitada ou em pe, como ficou da ultima vez
                Logo { id: logoItem; z: 18; anchors.fill: parent; Component.onCompleted: if (cx.logoAoLigar) comeca() }

                Connections { target: cx
                    function onAviso(t) { toast.mostra(t) }
                    function onPedeAbrir(i) {
                        if (modoMus.quer) modoMus.sai()
                        pesqSolta.fecha(); if (raiz.visivel(i)) { raiz.gaveta = false; raiz.central = false; raiz.mais = false }      // nada pode ficar por cima do link
                        if (raiz.acha(i) >= 0) { if (!raiz.visivel(i)) raiz.abre(i, "cheia", 0, 0); return }
                        if (raiz.dividida || raiz.espera[i] || abertura.indo) return
                        raiz.gaveta = false; raiz.central = false; raiz.mais = false; raiz.espera[i] = "cheia"; abertura.abre(i, null) }      // ainda fechado: a folha dele ja sobe, em vez de surgir do nada
                }
                Provas {}
                Aquece {}
                Passa {}
            }
        }
    }
    defaultSeat.keymap.layout: "br"
    XdgShell { onPopupCreated: (popup, xdgSurface) => raiz.popNasce(popup, xdgSurface); onToplevelCreated: (toplevel, xdgSurface) => { toplevel.sendConfigure(Qt.size(raiz.width, raiz.areaH), [1, 4]); espera1.createObject(comp, { t: toplevel, s: xdgSurface }) } }
    // o app diz o nome dele (app_id) logo depois de criar a janela
    Component { id: espera1; Timer { property var t; property var s; interval: 30; repeat: true; running: true; property int n: 0; onTriggered: { if (!t) { destroy(); return } if (t.appId || ++n > 20) { stop(); raiz.chegou(t, s); destroy() } } } }
    XdgDecorationManagerV1 { preferredMode: XdgToplevel.ServerSideDecoration }
    TextInputManager {}
}
