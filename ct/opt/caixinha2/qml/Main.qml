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
import "pesquisa" as Pq
import "pecas/MenuLugar.js" as Lugar

WaylandCompositor {
    id: comp
    property alias janela: win
    socketName: cx.soquete
    WaylandOutput {
        id: saida
        sizeFollowsWindow: false; scaleFactor: raiz.densidade; manufacturer: "Caixinha"; model: "HDMI"
        availableGeometry: Qt.rect(0, 0, raiz.width, raiz.areaH)
        window: Window {
            id: win
            property Item raizItem: raiz
            property Item ponteiroItem: ponteiro
            visible: true; visibility: Window.FullScreen; color: "black"; title: "Caixinha 2.0"
            Item {
                id: raiz
                readonly property int densidade: 2
                readonly property var tela: saida
                readonly property bool virada: cx.giro % 180 !== 0          // o desenho esta girado em relacao ao monitor
                readonly property bool paisagem: win.width > 0 && (win.width > win.height) !== virada      // tela deitada: 1280 x 720
                readonly property real vao: paisagem ? width : areaH          // lado por onde a tela se divide
                readonly property int longo: Math.round(1280 * 100 / Math.max(60, Math.min(130, (aj.v.tela_escala || {})[paisagem ? "deitada" : "pe"] || 100)) / 32) * 32      // a mesma conta do giro.py
                width: paisagem ? longo : longo * 9 / 16; height: paisagem ? longo * 9 / 16 : longo; anchors.centerIn: parent; rotation: cx.giro
                scale: Math.min((virada ? win.height : win.width) / width, (virada ? win.width : win.height) / height)
                onLongoChanged: Qt.callLater(cabe)
                onPaisagemChanged: cabe()
                function cabe() { cortina.cobre(); gaveta = false; central = false; mais = false; bandeja = false; guardados = false; teclado = false; corteDoPar = 0; encaixe.esquece(); if (dividida) corte = vao / 2
                    var s = Object.assign({}, soltas); for (var k in s) { var g = s[k], w = Math.min(g.w, width - 20), h = Math.min(g.h, height - 90); s[k] = Object.assign({}, g, { w: w, h: h, x: Math.max(0, Math.min(width - w, g.x)), y: Math.max(0, Math.min(height - 84 - h, g.y)), max: null }) } soltas = s; versao++ }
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
                FrameAnimation { running: raiz.vivoN > 0; onTriggered: { var d = Math.min(.05, frameTime); if (raiz.vivoT > 2400) raiz.vivoS = -1; else if (raiz.vivoT < 15) raiz.vivoS = 1
                    raiz.vivoV += (raiz.vivoS * [.5, 1, 1.9][est.c.vivo_vel === undefined ? 1 : est.c.vivo_vel] - raiz.vivoV) * Math.min(1, d * .8); raiz.vivoT += d * raiz.vivoV } }
                // -- hora
                property string hora; property string dia; property date agora: new Date()
                Timer { interval: 1000; repeat: true; running: true; triggeredOnStart: true; onTriggered: { var d = new Date(); raiz.agora = d; raiz.hora = Qt.formatTime(d, "HH:mm")
                    raiz.dia = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"][d.getDay()] + ", " + d.getDate() + " de " + ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"][d.getMonth()] } }
                // -- janelas: a = tela cheia ou metade de cima, b = metade de baixo (0 = vazio)
                property int a: 0
                property int b: 0
                property bool dividida: false
                property real corte: vao / 2
                property real corteDoPar: 0     // onde estava a divisoria quando os dois guardaram juntos
                property bool mexeCorte: false
                readonly property int areaH: height   // os apps usam a tela toda; a barra flutua por cima
                property int seq: 0
                property int versao: 0
                property var tops: ({})
                property var espera: ({})       // app -> onde a janela dele deve nascer
                property alias barraItem: barra
                property bool gaveta: false
                property bool central: false
                property bool teclado: false
                property bool bandeja: false
                property bool guardados: false
                onGuardadosChanged: if (guardados) { gaveta = false; central = false; mais = false; bandeja = false; ajustesSolto.aberto = false }
                property string daBandeja: ""     // app aberto por ela: a janelinha nasce no canto, em cima da setinha
                onBandejaChanged: if (bandeja) { guardados = false; gaveta = false; central = false; mais = false; ajustesSolto.aberto = false }
                property bool mais: false      // painel do "+N"
                property int camera: 0
                readonly property bool buscando: (gaveta && gavetaItem.digitando) || !!campo
                property var campo: null       // quem recebe o que for digitado, quando e a propria caixinha (galeria)
                function escreveEm(c) { campo = c; teclado = !!c }
                onTecladoChanged: if (!teclado && campo) campo.digitando = false
                property bool livre: a === 0 && !dividida
                // -- barra: fixa no inicio; com app na tela ela desce e fica a pilula (3,5 s a vista; o toque ali vale sempre)
                property bool docaSubiu: false
                readonly property bool docaPresa: voo.naBarra || gaveta || central || ajustesSolto.aberto || mais || bandeja || guardados || arrasto.ativo || (menuApp.aberto && (menuApp.de === "barra" || menuApp.de === "mais"))
                readonly property bool docaVista: (livre && !abertura.indo && !inicioItem.editando && !inicioItem.organizando && !inicioItem.galeriaItem.aberta && !inicioItem.persItem.aberta) || docaSubiu || docaPresa
                onDocaPresaChanged: if (!livre && docaPresa) docaSubiu = true
                onVersaoChanged: { anota(); docaSubiu = false; pilula.lembra() }
                onDocaVistaChanged: pilula.lembra()
                ListModel { id: lista }
                readonly property var janelas: lista
                // menus e listas que os apps abrem por cima da janela
                property var pops: ({})
                ListModel { id: listaPops }
                readonly property var menusApps: listaPops
                function popPai(x) { for (var k in pops) if (pops[k].s === x.p.parentXdgSurface) return pops[k]; return null }
                function popRaiz(x) { var q; while ((q = popPai(x))) x = q; return x.p.parentXdgSurface }
                function popPos(x, lim) { var q = popPai(x), g = x.s.windowGeometry; return Lugar.lugar(x.p, g.width ? g : x.p.positionerSize, q ? popPos(q, lim) : { x: 0, y: 0 }, lim) }      // lim: a tela, visto da janela do app
                function popNasce(p, s) { var u = ++seq; pops[u] = { p: p, s: s }; listaPops.append({ uid: u }) }
                function popSome(u) { for (var i = 0; i < listaPops.count; i++) if (listaPops.get(i).uid === u) { listaPops.remove(i); break } delete pops[u] }
                onGavetaChanged: { if (gaveta) { central = false; mais = false; bandeja = false; guardados = false; gavetaItem.reabre() } else gavetaItem.fechaPasta(); gavetaItem.digitando = false; teclado = false }
                onMaisChanged: if (mais) { gaveta = false; central = false; bandeja = false; guardados = false }
                onCentralChanged: if (central) { bandeja = false; guardados = false }

                property var vivas: ({})          // quantas imagens ao vivo de cada camera estao a vista (Video.qml)
                property Item sobMouse: null      // botao embaixo do mouse (passa.cpp)
                readonly property var telas: ["relogio", "cameras", "casa", "links", "ajustes", "arquivos", "lixeira", "video", "musicas", "fotos", "monitor", "devquiron"]      // paginas da propria caixinha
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
                function visivel(id) { var i = acha(id); if (i < 0) return false; var u = lista.get(i).uid; return a === u || (dividida && b === u) || ehSolta(u) }
                function identDe(u) { for (var i = 0; i < lista.count; i++) if (lista.get(i).uid === u) return lista.get(i).ident; return "" }
                function nomeApp(id) { var x = app(id); return x ? x.nome : "" }
                function nomeDe(u) { var x = app(identDe(u)); return x ? x.nome : identDe(u) }
                function poe(u, onde) {
                    desprende(u); foco = u
                    var c0 = corteDe(u), o0 = onde === "cheia" ? 0 : outroDe(u, onde); if (par.indexOf(u) >= 0) par = []
                    if (onde === "cheia") { if (dividida && (a === u || b === u)) { a = u; b = 0; dividida = false } else { a = u; b = 0; dividida = false } }
                    else {
                        if (!dividida) { corte = c0; encaixe.esquece() }
                        dividida = true
                        if (onde === "cima") { a = u; b = o0 } else { b = u; a = o0 } }
                    versao++ }
                // onde fica a divisoria se este app for para uma metade: a de agora, a do par guardado, ou o meio
                function corteDe(u) { return dividida ? corte : u && !arrasto.separa && par.indexOf(u) >= 0 && corteDoPar ? corteDoPar : vao / 2 }
                // e quem fica na outra metade (0 = ainda vai escolher)
                function outroDe(u, onde) {
                    if (dividida) { var o = onde === "cima" ? b : a; return o && o === u ? (onde === "cima" ? a : b) : o }      // ja estava do outro lado: os dois trocam
                    if (u && !arrasto.separa && par.indexOf(u) >= 0) return par[0] === u ? par[1] : par[0]
                    return a === u ? 0 : a }
                function nova(ident, interno, t) { var u = ++seq; if (t) { tops[u] = t; tops = tops } lista.append({ uid: u, ident: ident, interno: interno }); return u }
                function abre(id, onde, x, y) {
                    if (modoMus.quer) modoMus.sai()
                    if (id === "busca") return pesqSolta.abre(null, "g")
                    if ((abertura.indo && abertura.ident === id) || (voo.indo && voo.ident === id)) return
                    gaveta = false; central = false; mais = false
                    var i = acha(id), folha = onde === "cheia" && !dividida
                    if (i >= 0) { var u = lista.get(i).uid
                        if (onde === "cheia" && soltas[u]) { if (ehSolta(u) && foco === u) return minimiza(u); return solta(u) }
                        if (onde === "cheia" && par.indexOf(u) >= 0) { var q = par; par = []; a = q[0]; b = q[1]; corte = corteDoPar || vao / 2; dividida = true; foco = u; versao++; return }
                        if (onde === "cheia" && (a === u || (dividida && b === u))) return minimiza(u)   // tocar no app que ja esta na tela guarda ele
                        return folha ? abertura.abre(id, () => poe(u, onde)) : visivel(id) ? poe(u, onde) : voo.abre(id, lugarDe(onde, id), () => poe(u, onde)) }
                    if (chegando.indexOf(id) >= 0) { espera[id] = onde; if (folha) abertura.abre(id, null); else voo.abre(id, lugarDe(onde, id), null); jaChegou(id); return }
                    if (telas.indexOf(id) < 0 && cx.lanca(id)) { espera[id] = onde; if (folha) abertura.abre(id, null); else { voo.abre(id, lugarDe(onde, id), null); abreMetade(onde) } return }
                    if (folha) { var n = nova(id, true, null); abertura.abre(id, () => poe(n, onde)) } else { var n2 = nova(id, true, null); voo.abre(id, lugarDe(onde, id), () => poe(n2, onde)) } }
                // o app ainda vai nascer: quem esta na tela ja abre espaco para ele, em vez de esperar
                function abreMetade(onde) { if (dividida || !a || (onde !== "cima" && onde !== "baixo")) return; corte = vao / 2; encaixe.esquece(); voo.reserva = true; if (onde === "cima") { b = a; a = 0 } dividida = true; versao++ }
                // abre ou traz para a frente, sem nunca guardar (menu, gaveta, arrastar)
                function mostra(id, onde) { if (onde === "cheia" && visivel(id)) { if (ehSolta(uidDe(id))) traz(uidDe(id)); else if (dividida) poe(uidDe(id), "cheia") } else abre(id, onde, 0, 0) }
                property var chegando: []       // abrindo minimizados: ja tem lugar na barra, girando
                function jaChegou(id) { if (chegando.indexOf(id) >= 0) { chegando = chegando.filter(x => x !== id); versao++ } }
                function abreMinimizado(id) { if (chegando.indexOf(id) >= 0 || !cx.lanca(id)) return; gaveta = false; mais = false; espera[id] = "min"; chegando = chegando.concat([id]); versao++; voo.abre(id, null, null); demora.restart() }
                Timer { id: demora; interval: 25000; onTriggered: { if (raiz.chegando.length) raiz.avisa("O app demorou para abrir"); raiz.chegando = []; raiz.versao++ } }
                // onde a folha do Voo.qml termina
                function nasce(id) { var n = Object.keys(soltas).length % 4; return id && daBandeja === id ? { x: width - 482, y: raiz.pe - 8 - Math.min(660, raiz.pe - 20), w: 470, h: Math.min(660, raiz.pe - 20), r: 18 } : paisagem ? { x: 200 + n * 60, y: 24 + n * 26, w: 760, h: 540, r: 18 } : { x: 60 + n * 34, y: 130 + n * 60, w: 600, h: 640, r: 18 } }
                function lugarDe(onde, id) { if (onde === "janela") return nasce(id); return Object.assign({ r: 22 }, metade(onde, corteDe(uidDe(id)))) }
                // "cima" e "baixo" sao esquerda e direita com a tela deitada
                function metade(onde, c) { var ini = onde === "baixo" ? c + 7 : 0, t = onde === "baixo" ? vao - c - 7 : c - 7; return paisagem ? { x: ini, y: 0, w: t, h: areaH } : { x: 0, y: ini, w: width, h: t } }
                function nomeMetade(onde) { return paisagem ? (onde === "cima" ? "Metade da esquerda" : "Metade da direita") : onde === "cima" ? "Metade de cima" : "Metade de baixo" }
                // -- apps soltos em janela: uid -> {x, y, w, h, on, z, max}. E o par que foi guardado junto
                property var soltas: ({})
                property int foco: 0
                property int altoZ: 0
                property var par: []
                function abreSolto(id) { gaveta = false; central = false; mais = false; var u = uidDe(id), g = soltas[u]
                    if (u) return visivel(id) ? solta(u) : voo.abre(id, g ? { x: g.x, y: g.y, w: g.w, h: g.h, r: 18 } : lugarDe("janela", id), () => solta(u))
                    if (chegando.indexOf(id) >= 0) { espera[id] = "janela"; voo.abre(id, lugarDe("janela", id), null); return jaChegou(id) }
                    if (telas.indexOf(id) < 0 && cx.lanca(id)) { espera[id] = "janela"; voo.abre(id, lugarDe("janela", id), null) } else { u = nova(id, true, null); voo.abre(id, lugarDe("janela", id), () => solta(u)) } }
                function janelasDe(id) { var l = []; for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.ident === id && !w.saindo) l.push(w) } return l }
                function janelaDe(id) { var l = janelasDe(id).filter(w => w.pronto && w.miolo.width > 0); return l[0] || null }
                function ehSolta(u) { return !!soltas[u] && soltas[u].on }
                function mexeSolta(u, d) { var s = Object.assign({}, soltas); s[u] = Object.assign({}, s[u], d); for (var k of ["x", "y", "w", "h"]) s[u][k] = Math.round(s[u][k] / 2) * 2; soltas = s }   // par = pixel inteiro na tela: sem fresta
                function traz(u) { foco = u; if (soltas[u].z !== altoZ || !altoZ) mexeSolta(u, { z: ++altoZ }) }
                function viraJanela(u) { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.uid === u && w.naTela) w.vira() } }
                function solta(u) { if (!u) return; viraJanela(u); if (!soltas[u]) { var g = nasce(identDe(u)); if (a === u || b === u) tiraDaTela(u); mexeSolta(u, { x: g.x, y: g.y, w: g.w, h: g.h, on: true, max: null }) } else mexeSolta(u, { on: true }); if (daBandeja && daBandeja === identDe(u)) { flutU = u; daBandeja = "" } traz(u); versao++ }
                // aberto pela bandeja: tocar fora guarda, como na central. Arrastou ou mudou o tamanho: vira janela solta comum
                property int flutU: 0
                function aumenta(u) { viraJanela(u); var g = soltas[u]; if (g.max) mexeSolta(u, Object.assign({}, g.max, { max: null })); else mexeSolta(u, { max: { x: g.x, y: g.y, w: g.w, h: g.h }, x: 0, y: 0, w: width, h: height - 84 }); traz(u) }
                function desprende(u) { viraJanela(u); if (soltas[u]) { var s = Object.assign({}, soltas); delete s[u]; soltas = s } }
                function uidDe(id) { var i = acha(id); return i < 0 ? 0 : lista.get(i).uid }
                // -- por cima dos apps
                readonly property real pe: teclado ? tecladoItem.y : docaVista ? height - 74 : height - 14      // ate onde vai o que aparece embaixo
                readonly property bool sobreposto: gaveta || central || mais || bandeja || guardados || trocaItem.aberta || !!clipe.ev || fotoItem.aberta || passeio.aberto || confirma.aberta || menuApp.aberto || ajustesSolto.aberto || pesqSolta.aberta
                readonly property real kronosY: kronos.aberto ? kronos.parent.height - kronos.height : height
                function devolveFoco() { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.naTela && w.sup) { w.foca(); return } } }
                property var momentoCam: null     // { cam, t, id }: a tela de cameras vai para essa hora (cameras/Momento.qml)
                function abreAviso(a) { abreCamera(a.cam); if (a.inicio) momentoCam = { cam: a.cam, t: a.inicio, id: a.evento || "" } }
                function abreCamera(c) { var i = cx.cameras.findIndex(x => x.id === c); if (i >= 0) camera = i; mostra("cameras", "cheia") }
                function soltaPip(c) { pip.abre(c); if (uidDe("cameras")) tira(uidDe("cameras")) }
                property bool cameraCheia: false
                function atalho(n, v) { if (n) acoes.faz(n, v) }                                   // teclas: atalhos.cpp
                function escapa() { if (modoMus.quer) modoMus.sai(); else if (buscaMus.aberta) buscaMus.fecha(); else if (pesqSolta.aberta) pesqSolta.fecha(); else if (trocaItem.aberta) trocaItem.fecha(); else if (confirma.aberta) confirma.aberta = false; else if (clipe.ev) clipe.fecha(); else if (passeio.aberto) passeio.aberto = false; else if (fotoItem.aberta) { if (fotoItem.info) fotoItem.info = false; else fotoItem.fecha() } else if (cameraCheia) cameraCheia = false; else if (menuApp.aberto) menuApp.aberto = false; else if (menu.aberto) menu.aberto = false; else if (ajustesSolto.aberto) ajustesSolto.aberto = false; else if (inicioItem.organizando) inicioItem.organiza(false); else { gaveta = false; central = false; mais = false; bandeja = false; guardados = false } }
                function avisa(t) { toast.mostra(t) }
                function tocaClipe(e) { clipe.abre(e) }
                readonly property int lixo: arq.lixo
                function esvaziaLixo() { if (!arq.lixo) return avisa("A lixeira já está vazia"); pergunta("Esvaziar a lixeira?", (arq.lixo === 1 ? "1 item será apagado" : arq.lixo + " itens serão apagados") + " de vez. Não dá para recuperar depois.", "Esvaziar", () => arq.esvazia()) }
                // as fotos que passam para o lado: as da pasta aberta, as recentes ou todas
                function vizinhas(p) { for (var l of [arq.itens, arq.inicio.recentes]) if (l.some(f => f.p === p)) return l; return gd.w.fotos.concat(gd.w.capturas).map(x => ({ p: x, n: x.split("/").pop(), t: "img", g: "", q: "" })) }
                // abrir pelo Arquivos ou por fora: cada tipo no app dele
                Connections { target: arq; function onAviso(t) { raiz.avisa(t) } function onPedeFoto(p) { fotoItem.abre(p, raiz.vizinhas(p)) } function onPedeVideo(p) { vid.abre(p); raiz.mostra("video", "cheia") } function onPedeMusica(p) { ms.tocaArquivo(p); raiz.mostra("musicas", "cheia") } }
                Connections { target: ms; function onAviso(t) { raiz.avisa(t) } }
                function pergunta(t, x, b, f) { confirma.abre(t, x, b, f) }
                function tocaAparelho(id) { var a = raiz.aparelhos[id]; if (!a) return; if (a.pergunta) confirma.abre(a.nome, "Agora: " + a.estado.toLowerCase() + ". Quer mesmo acionar?", "Acionar", () => wd.toca(id)); else wd.toca(id) }
                function minimiza(u) {
                    if (ehSolta(u)) { mexeSolta(u, { on: false }); versao++; return }
                    if (dividida && a && b && aj.v.min_par === "juntos") { corteDoPar = encaixe.antes || corte; par = [a, b]; dividida = false; a = 0; b = 0; versao++; return }      // o par guarda junto
                    if (!dividida && a === u) return abertura.volta(identDe(u), () => tiraDaTela(u))
                    tiraDaTela(u) }
                function tiraDaTela(u) {
                    if (dividida) { var r = a === u ? b : a; dividida = false; a = r; b = 0 } else if (a === u) a = 0
                    versao++ }
                function tira(u) { if (a === u || b === u) { if (dividida) tiraDaTela(u); else minimiza(u) } else if (ehSolta(u)) minimiza(u) }
                function some(u) { for (var i = 0; i < lista.count; i++) if (lista.get(i).uid === u) { lista.remove(i); break } delete tops[u]; desprende(u); if (par.indexOf(u) >= 0) par = []; versao++ }
                function fecha(u) {
                    for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (!w || w.uid !== u) continue
                        if (w.interno) { delete naBarra[w.ident]; if (visivel(w.ident)) { recolhe = w.ident; tira(u) } else versao++ } else { var n = pidDe(u); w.topo.toplevel.sendClose(); if (n) forca.fila.push([Date.now() + 2000, u, n, w.ident]); forca.start() } } }
                function pidDe(u) { var t = tops[u]; return t && t.surface && t.surface.surface && t.surface.surface.client ? t.surface.surface.client.processId : 0 }
                // nao fechou, ou so escondeu a janela : encerra o programa, a nao ser que ele esteja na bandeja. Se ele tem outra janela aberta, deixa
                Timer { id: forca; property var fila: []; interval: 400; repeat: true; running: false; onTriggered: { var h = Date.now(), sobra = []; for (var f of fila) { if (f[0] > h) { sobra.push(f); continue } var outra = false; for (var k in raiz.tops) if (+k !== +f[1] && raiz.pidDe(k) === f[2]) outra = true; if (!outra && !bj.temIcone(f[3])) cx.mata(f[2]) } fila = sobra; if (!sobra.length) stop() } }
                function forcaFechar(id) { var t = tops[uidDe(id)]; if (!t) return fecha(uidDe(id)); if (t.surface.surface) cx.mata(t.surface.surface.client.processId); avisa(app(id).nome + " foi forçado a parar") }
                function vaiInicio() { if (inicioItem.pastaItem.aberta) inicioItem.pastaItem.fecha(); if (abertura.indo) return abertura.cancela(); inicioItem.vaiCasa(livre); if (a && !dividida) { gaveta = false; central = false; mais = false; abertura.volta(identDe(a), limpaTela) } else limpaTela() }
                function limpaTela() { inicioItem.galeriaItem.aberta = false; inicioItem.persItem.aberta = false; inicioItem.editando = false; inicioItem.organiza(false); gaveta = false; central = false; mais = false; bandeja = false; guardados = false; ajustesSolto.aberto = false; if (dividida && a && b && aj.v.min_par === "juntos") par = [a, b]; dividida = false; a = 0; b = 0; var s = Object.assign({}, soltas); for (var k in s) s[k] = Object.assign({}, s[k], { on: false }); soltas = s; versao++ }
                function chegou(t, s) {
                    if (nativos.espera(t.appId || "")) return nativos.recebe(t, s)
                    if (bw.espera(t.appId || "")) return bw.recebe(t, s)
                    if (t.parentToplevel) { }      // caixas de dialogo tambem viram janela cheia neste prototipo
                    var id = cx.appDaJanela(t.appId || ""); jaChegou(id)
                    var onde = espera[id] || "cheia"; delete espera[id]
                    if (onde === "min") { nova(id, false, { toplevel: t, surface: s }); versao++; return }
                    if (onde === "janela") { var uj = nova(id, false, { toplevel: t, surface: s }); if (voo.indo && voo.ident === id) voo.depois(() => solta(uj)); else solta(uj); return }
                    if (onde === "cheia" && dividida && (!a || !b)) onde = a ? "baixo" : "cima"   // ha uma metade esperando app
                    var u = nova(id, false, { toplevel: t, surface: s })
                    if (onde === "cheia" && !dividida && abertura.indo && abertura.ident === id) abertura.depois(() => poe(u, onde)); else if (voo.indo && voo.ident === id) voo.depois(() => poe(u, onde)); else poe(u, onde) }
                function tecla(t) { if (campo) return campo.letra(t); if (gaveta) { if (!gavetaItem.digitando) { gavetaItem.campo = "busca"; gavetaItem.digitando = true } gavetaItem.letra(t); return }
                    cx.digita(t) }
                function especial(q) { if (campo) { if (q === Qt.Key_Backspace) campo.apaga(); else campo.pronto(); return }
                    if (gaveta && gavetaItem.digitando) { if (q === Qt.Key_Backspace) gavetaItem.apaga(); else { teclado = false; gavetaItem.fechaPasta() } return }
                    cx.especial(q) }

                Fundo { anchors.fill: parent; letras: true; para: (!raiz.livre && !abertura.indo) || descanso.cobre || modoMus.cobre }
                Inicio { id: inicioItem; z: ocupado || organizando || galeriaItem.aberta || persItem.aberta ? 4 : 0; anchors.fill: parent; opacity: raiz.livre ? abertura.q.ho : 0; scale: raiz.livre && !raiz.gaveta && !raiz.central && !ajustesSolto.aberto && !logoItem.cobre && !modoMus.quer ? 1 : .94; visible: opacity > 0 && !descanso.cobre && !modoMus.cobre
                    transform: [Scale { origin.x: abertura.q.hx; origin.y: abertura.q.hyo; xScale: abertura.q.hs; yScale: abertura.q.hs }, Translate { y: abertura.q.hy }]
                    Behavior on opacity { enabled: !abertura.ativa; NumberAnimation { duration: 240 } } Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } }
                // atras das duas metades, so com a divisao parada: a borda delas cai em meio pixel do monitor e o papel de parede vazava como uma linha.
                // Some na hora ao sair, senao escurece o inicio
                Rectangle { anchors.fill: parent; color: "black"; visible: pux.assentou }
                Dividir { id: escolhe }      // metade vazia: escolher o segundo app
                Repeater { id: reps; model: lista; Janela { z: lugar === "janela" ? 3.2 + Math.min(.8, raiz.soltas[uid].z * .0005) : naTela ? comMenu ? 2.1 : 2 : 1 } }

                MouseArea { z: 3.1; anchors.fill: parent; visible: !!raiz.flutU && raiz.ehSolta(raiz.flutU); onPressed: { var u = raiz.flutU; raiz.flutU = 0; raiz.minimiza(u) } }
                Encaixe { id: encaixe }
                // puxador da tela dividida
                Item { id: pux; visible: raiz.dividida; z: 3; readonly property bool pe: !raiz.paisagem
                    function jan(u) { raiz.versao; reps.count; for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && u && w.uid === u && w.f === 1) return w } return null }
                    readonly property var ja: jan(raiz.a); readonly property var jb: jan(raiz.b)
                    readonly property bool assentou: raiz.dividida && (!raiz.a || (!!ja && (raiz.mexeCorte || Math.abs((pe ? ja.y + ja.height : ja.x + ja.width) - raiz.corte + 7) < 3))) && (!raiz.b || !!jb)      // so aparece com os apps no lugar
                    readonly property real onde: raiz.mexeCorte || !(ja || jb) ? raiz.corte : jb ? (pe ? jb.y : jb.x) - 7 : (pe ? ja.y + ja.height : ja.x + ja.width) + 7       // colado na janela, inclusive no meio da animacao
                    x: pe ? 0 : onde - 22; y: pe ? onde - 22 : 0; width: pe ? raiz.width : 44; height: pe ? 44 : raiz.areaH
                    Rectangle { anchors.centerIn: parent; readonly property int gr: pux.assentou ? 14 : 16; width: pux.pe ? parent.width : gr; height: pux.pe ? gr : parent.height; color: "black"; opacity: pux.ja || pux.jb ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } }      // o vao entre os dois
                    Rectangle { opacity: pux.assentou ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 160 } } anchors.centerIn: parent; readonly property int l: pm.pressed ? 92 : 68; width: pux.pe ? l : 6; height: pux.pe ? 6 : l; radius: 3; color: "white"; opacity: .88 }
                    MouseArea { id: pm; anchors.centerIn: parent; width: pux.pe ? 220 : 44; height: pux.pe ? 44 : 220; preventStealing: true; property real y0; property bool mexeu: false
                        onPressed: e => { y0 = pux.pe ? e.y : e.x; mexeu = false }
                        onPositionChanged: e => { var q = mapToItem(raiz, e.x, e.y), y = pux.pe ? q.y : q.x; if (!mexeu && Math.abs((pux.pe ? e.y : e.x) - y0) < 10) return; mexeu = true; raiz.mexeCorte = true; menu.aberto = false; raiz.corte = encaixe.prende(y) }
                        onReleased: { if (!mexeu) { menu.aberto = !menu.aberto; return } raiz.mexeCorte = false; var h = raiz.vao, meio = Math.abs(raiz.corte - h / 2) < (encaixe.ativo ? 20 : 60); if (meio) raiz.corte = encaixe.prende(h / 2); encaixe.escolheu(meio) } }
                }
                MenuDivisao { id: menu; z: 6 }
                Connections { target: raiz; function onDivididaChanged() { menu.aberto = false } }


                MouseArea { z: 5; anchors.fill: parent; visible: raiz.gaveta || raiz.mais || raiz.bandeja || raiz.guardados; acceptedButtons: Qt.AllButtons; onPressed: { raiz.gaveta = false; raiz.mais = false; raiz.bandeja = false; raiz.guardados = false } }
                Gaveta { id: gavetaItem; z: 5; x: 14; readonly property real base: raiz.teclado ? tecladoItem.lugar - 10 : raiz.height - 86
                    y: base - height + (raiz.gaveta ? 0 : 26); opacity: raiz.gaveta ? 1 : abertura.daGaveta ? abertura.q.go : 0; visible: opacity > 0; enabled: raiz.gaveta
                    transform: Translate { y: abertura.q.gy }
                    Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } Behavior on opacity { enabled: !abertura.daGaveta; NumberAnimation { duration: 160 } } }
                BarraMais { z: 6.5 }
                Bj.Bandeja { id: bandejaItem; z: 6.5 }
                Gd.Painel { id: painelGuardados; z: 6.5 }
                Flutuante { id: casaSolta; z: 4.2 }
                Central { id: centralItem; z: 6 }
                property string ajustesPag: ""      // pagina para abrir nos Ajustes em tela cheia
                property var assistentePede: null   // { parte, central, ajustes }: onde abrir o app Assistente de voz
                Aj.Solto { id: ajustesSolto; z: 6.2 }
                // barra levantada por cima de um app: tocar fora so a guarda
                MouseArea { z: 4.5; anchors.fill: parent; visible: raiz.docaSubiu && !raiz.livre && !raiz.docaPresa; onPressed: raiz.docaSubiu = false }
                Timer { interval: 4000; running: raiz.docaSubiu && !raiz.docaPresa && !barra.tocando; onTriggered: raiz.docaSubiu = false }
                Barra { id: barra; z: 7; enabled: raiz.docaVista; x: 8; width: raiz.width - 16; height: 66; y: raiz.docaVista ? raiz.height - 74 : raiz.height + 36; opacity: raiz.docaVista ? 1 : 0; visible: y < raiz.height + 32
                    Behavior on y { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 220 } } }
                Abertura { id: abertura; z: 7.5; anchors.fill: parent }
                Voo { id: voo; z: abertura.z; anchors.fill: parent }
                Miniaturas { id: miniaturas; z: 7.3 }
                Item { id: pilula; z: 7; width: 220; height: 32; x: (raiz.width - width) / 2; y: raiz.height - 32; visible: !raiz.docaVista && !raiz.livre
                    function lembra() { if (raiz.docaVista) { apaga.stop(); risco.vista = false } else { risco.vista = true; apaga.restart() } }
                    Timer { id: apaga; interval: 3500; onTriggered: risco.vista = false }
                    Rectangle { id: risco; property bool vista: false; width: 130; height: 6; radius: 3; anchors.horizontalCenter: parent.horizontalCenter; y: 17; color: "white"; border.width: 1; border.color: "#30000000"
                        opacity: vista ? .8 : 0; Behavior on opacity { NumberAnimation { duration: risco.vista ? 200 : 600 } } }
                    MouseArea { anchors.fill: parent; preventStealing: true; onPressed: raiz.docaSubiu = true } }
                Teclado { id: tecladoItem; z: fotoItem.aberta ? 9.5 : 8; width: 704; x: (raiz.width - width) / 2; height: 374; readonly property real lugar: raiz.height - (raiz.docaVista ? 84 : 8) - height; y: raiz.teclado ? lugar : raiz.height + 10; visible: y < raiz.height + 5; Behavior on y { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } onLetra: t => raiz.tecla(t); onEspecial: q => raiz.especial(q) }

                // app no dedo, previa da metade, menu do app
                Zonas { id: zonas; z: 9 }
                Destinos { id: destinos; z: 9 }
                Arrasto { id: arrasto; z: 9 }
                MenuApp { id: menuApp; z: 9.5 }

                Rectangle { id: toast; function mostra(t) { tt.text = t; opacity = 1; ts.restart() } z: 10; opacity: 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 180 } } y: 40; width: Math.min(660, tt.implicitWidth + 48); height: 54; radius: 27; anchors.horizontalCenter: parent.horizontalCenter; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .15)
                    Txt { id: tt; anchors.centerIn: parent; width: Math.min(implicitWidth, 612); tam: 17 } Timer { id: ts; interval: 3200; onTriggered: toast.opacity = 0 } }
                Acoes { }
                Aparece { id: aparece; z: 8.5 }
                Cam.Pip { id: pip; z: 7.8 }
                BuscaMus { id: buscaMus; z: 7.9 }
                Pq.Solta { id: pesqSolta; z: 7.9 } Pq.Buscador { id: bw }
                Pilha { id: pilhaAvisos; z: 8.6 }
                ModoMusica { id: modoMus; z: 8.2 }
                TrocaApp { id: trocaItem; z: 9.7 }
                Nativos { id: nativos }
                Fo.Foto1 { id: fotoItem; anchors.fill: parent; z: 9.3 } Fo.Passeio { id: passeio; anchors.fill: parent; z: 9.35 } Connections { target: ft; function onPedePasseio() { if (JSON.parse(ft.dias).length) passeio.abre([].concat.apply([], JSON.parse(ft.dias).map(d => d.l))); else esperaFotos.restart() } } Timer { id: esperaFotos; interval: 1500; onTriggered: { var l = [].concat.apply([], JSON.parse(ft.dias).map(d => d.l)); if (l.length) passeio.abre(l); else raiz.avisa("Nenhuma foto na caixinha") } }      // por cima de tudo: fechar volta para onde estava
                Clipe { id: clipe; z: 9.6 }
                Codigo { z: 10.5 }
                Confirma { id: confirma; z: 9.8 }
                ModoTela { z: 12.5 }
                // virou a tela ou mudou a escala: cobre enquanto tudo acha o lugar novo
                Rectangle { id: cortina; z: 12; anchors.fill: parent; color: raiz.painel; opacity: 0; visible: opacity > 0
                    function cobre() { abreCortina.stop(); opacity = 1; abreCortina.start() }
                    SequentialAnimation { id: abreCortina; PauseAnimation { duration: 420 } NumberAnimation { target: cortina; property: "opacity"; to: 0; duration: 220 } } }
                property int relogioAba: -1      // aba do Relogio pedida de fora
                Tocando { z: 10.2; anchors.fill: parent }
                Descanso { id: descanso; z: 9.9; anchors.fill: parent }
                Binding { target: descansa; property: "impedido"; value: raiz.visivel("cameras") || pip.aberta || !!clipe.ev || fotoItem.aberta || passeio.aberto || inicioItem.ocupado || inicioItem.organizando || inicioItem.galeriaItem.aberta || inicioItem.persItem.aberta }
                RespostaVoz { z: 10.95; anchors.fill: parent }
                Kronos { id: kronos; z: 11; width: raiz.width }
                // dentro da tela ja girada: liga deitada ou em pe, como ficou da ultima vez
                Logo { id: logoItem; z: 18; anchors.fill: parent; Component.onCompleted: if (cx.logoAoLigar) comeca() }
                Moldura { z: 19 }
                // ponteiro do mouse que vem do PC
                Canvas { id: ponteiro; z: 20; width: 22; height: 30; visible: false
                    function mexeu(v) { visible = v; if (v) dorme.restart() }
                    Timer { id: dorme; interval: 5000; onTriggered: ponteiro.visible = false }
                    onPaint: { var c = getContext("2d"); c.reset(); c.moveTo(1, 1); c.lineTo(1, 22); c.lineTo(6, 17.5); c.lineTo(9.5, 26); c.lineTo(13, 24.5); c.lineTo(9.6, 16.4); c.lineTo(16, 16); c.closePath(); c.fillStyle = "#fff"; c.fill(); c.lineWidth = 1.6; c.lineJoin = "round"; c.strokeStyle = "#111"; c.stroke() } }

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
