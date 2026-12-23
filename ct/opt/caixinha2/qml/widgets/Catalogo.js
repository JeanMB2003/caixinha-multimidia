.pragma library
// Todos os widgets: tipo -> nome, secao da galeria, estilos (id, nome, arquivo, largura, altura) e o que da para personalizar.
// Widget novo = um .qml nesta pasta + uma linha aqui.
var FUNDO = [["fundo", "seg", "Fundo", [["tema", "Do tema"], ["claro", "Claro"], ["escuro", "Escuro"], ["nenhum", "Sem fundo"]]], ["transp", "desl", "Transparência do fundo", 0, 100, "%"], ["canto", "desl", "Cantos arredondados", 0, 48, ""]]
var TEXTO = [["texto", "desl", "Tamanho do texto", 70, 150, "%"]]
var COR = [["cor", "cor", "Cor de destaque"]]
// relogio: "auto" = preto em papel claro, branco em papel escuro; "destaque" = a cor do tema
var BASE = { fundo: "tema", transp: 14, canto: 24, texto: 100, cor: "tema" }
var T = {
    relogio: { nome: "Relógio", secao: "Relógio", icone: "schedule", est: [["fino", "Fino", "RelFino", 656, 214], ["cartao", "Cartão", "RelCartao", 300, 146], ["ponteiros", "Ponteiros", "RelPonteiros", 280, 280],
            ["empilhado", "Empilhado", "RelEmpilhado", 288, 308], ["anel", "Anel", "RelAnel", 176, 176], ["mes", "Mês", "RelMes", 330, 290], ["mundo", "Mundo", "RelMundo", 440, 126], ["frase", "Frase", "RelFrase", 330, 160], ["dia", "Dia", "RelDia", 148, 148]],
        ini: { cor: "auto", h24: true, segundos: false, data: true, fundoDe: { fino: "nenhum", frase: "nenhum" } },
        op: [["cor", "cor", "Cor do relógio"]].concat(TEXTO, FUNDO, [["h24", "liga", "Formato 24 horas"], ["segundos", "liga", "Mostrar segundos"], ["data", "liga", "Mostrar a data"]]) },
    camera: { nome: "Câmera", secao: "Câmeras", icone: "videocam", est: [["uma", "Uma câmera", "Camera", 404, 228], ["duas", "Duas lado a lado", "CameraDuas", 556, 206], ["imagem", "Só a imagem", "Camera", 200, 128]],
        ini: { camera: "", camAuto: 10, camSentido: "lado", cam1: "", cam2: "", imagem: "vivo", toque: "abrir", destaca: true, mostraNome: true },
        op: [["camera", "camera", "Qual câmera", ["uma", "imagem"]], ["camAuto", "seg", "Trocar sozinha", [[0, "Não"], [5, "5 s"], [10, "10 s"], [15, "15 s"], [30, "30 s"], [60, "1 min"]], ["uma", "imagem"]], ["camSentido", "seg", "Passar", [["lado", "De lado"], ["cima", "Para cima"]], ["uma", "imagem"]], ["cam1", "camera", "Primeira câmera", ["duas"]], ["cam2", "camera", "Segunda câmera", ["duas"]], ["imagem", "seg", "Imagem", [["vivo", "Sempre ao vivo"], ["foto", "Foto a cada minuto"], ["toque", "Ao tocar"]]], ["toque", "seg", "Ao tocar no widget", [["abrir", "Abrir Câmeras"], ["trocar", "Trocar de câmera"]], ["uma", "imagem"]],
            ["destaca", "liga", "Destacar quando detectar", "Borda e aviso de pessoa, carro ou animal"], ["mostraNome", "liga", "Mostrar o nome", "", ["uma", "duas"]], [FUNDO[0][0], FUNDO[0][1], FUNDO[0][2], FUNDO[0][3], ["duas"]], FUNDO[1].concat([["duas"]]), FUNDO[2]] },
    alertas: { nome: "Alertas de hoje", secao: "Câmeras", icone: "notifications", est: [["lista", "Alertas de hoje", "Alertas", 320, 300]], ini: { quais: "tudo" },
        op: [["quais", "seg", "Mostrar", [["tudo", "Tudo"], ["pessoa", "Pessoas"], ["carro", "Carros"]]]].concat(TEXTO, FUNDO) },
    eventos: { nome: "Eventos", secao: "Câmeras", icone: "event", est: [["lista", "Eventos com filtro", "Eventos", 320, 474]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    casa: { nome: "Casa", secao: "Casa", icone: "home", est: [["grade", "Luzes e aparelhos", "Casa", 656, 304]], ini: { aparelhos: [], colunas: 0, titulo: true, jeito: "lista" },
        op: [["aparelhos", "aparelhos", "Aparelhos no widget"], ["jeito", "seg", "Formato", [["lista", "Lista"], ["quadros", "Quadradinhos"]]], ["colunas", "seg", "Colunas", [[0, "Automático"], [1, "1"], [2, "2"], [3, "3"]]]].concat(COR, TEXTO, FUNDO, [["titulo", "liga", "Mostrar o título"]]) },
    luz: { nome: "Aparelho", secao: "Casa", icone: "lightbulb", est: [["botao", "Botão", "LuzBotao", 232, 112], ["brilho", "Luz com brilho", "LuzBrilho", 330, 136], ["dupla", "Vários botões", "LuzDupla", 232, 230]], ini: { aparelho: "", aparelhos: [], jeito: "quadros", cartao: false },
        op: [["aparelho", "aparelho", "Qual aparelho", ["botao", "brilho"]], ["aparelhos", "aparelhos", "Aparelhos no widget", ["dupla"]], ["jeito", "seg", "Formato", [["quadros", "Quadradinhos"], ["lista", "Lista"]], ["dupla"]], ["cartao", "liga", "Juntar em um cartão", "Um fundo só em volta dos botões", ["dupla"]]].concat(COR, TEXTO, FUNDO) },
    musica: { nome: "Música", secao: "Música", icone: "music_note", est: [["pilula", "Em linha", "MusPilula", 656, 104], ["volume", "Cartão", "MusVolume", 556, 146], ["capa", "Capa grande", "MusCapa", 300, 360]], ini: { lupa: true, minutos: true },
        op: [["barras", "seg", "Barras embaixo", [["nada", "Nenhuma"], ["tempo", "Tempo"], ["vol", "Volume"], ["dois", "Os dois"]]], ["lupa", "liga", "Mostrar a lupa", "Abre a busca flutuante"], ["minutos", "liga", "Mostrar os minutos", "Nas pontas da barra de tempo"]].concat(COR, TEXTO, FUNDO) },
    pesquisa: { nome: "Pesquisa", secao: "Pesquisa", icone: "search", est: [["dois", "Google e YouTube", "PesqBarra", 656, 72], ["google", "Barra do Google", "PesqBarra", 656, 72], ["youtube", "Barra do YouTube", "PesqBarra", 656, 72], ["gatalhos", "Google com atalhos", "PesqAtalhos", 656, 132], ["yatalhos", "YouTube com vídeos", "PesqAtalhos", 656, 244],
            ["gpeq", "Google pequeno", "PesqPequeno", 160, 150], ["ypeq", "YouTube pequeno", "PesqPequeno", 160, 150]], ini: {}, op: TEXTO.concat(FUNDO) },
    fotos: { nome: "Porta-retrato", secao: "Arquivos", icone: "photo_library", est: [["quadro", "Porta-retrato", "Fotos", 330, 330]], ini: { fotos: "fotos", cada: 15, mistura: true, encaixa: false, nomeFoto: false },
        op: [["fotos", "seg", "Quais fotos", [["fotos", "Todas"], ["fixos", "Favoritas"], ["capturas", "Capturas"]]], ["cada", "seg", "Trocar a cada", [[0, "Não"], [8, "8 s"], [15, "15 s"], [30, "30 s"], [60, "1 min"], [300, "5 min"]]], ["mistura", "liga", "Misturar a ordem"], ["encaixa", "liga", "Mostrar a foto inteira", "Sem cortar as beiradas"], ["nomeFoto", "liga", "Mostrar o nome"], FUNDO[2]] },
    videos: { nome: "Vídeo", secao: "Arquivos", icone: "movie", est: [["cartao", "Continuar assistindo", "VidCartao", 404, 270]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    arquivos: { nome: "Arquivos", secao: "Arquivos", icone: "folder", est: [["cartao", "Memória e atalhos", "ArqCartao", 330, 262], ["recentes", "Arquivos recentes", "ArqRecentes", 330, 300]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    caixinha: { nome: "Caixinha", secao: "Caixinha", icone: "tune", est: [["controles", "Controles rápidos", "Controles", 336, 312]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    bluetooth: { nome: "Bluetooth", secao: "Caixinha", icone: "bluetooth", est: [["lista", "Bluetooth", "Bluetooth", 368, 290]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    wifi: { nome: "Wi-Fi", secao: "Caixinha", icone: "wifi", est: [["lista", "Wi-Fi", "Wifi", 368, 290]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    servidor: { nome: "Uso do servidor", secao: "Servidor", icone: "monitor_heart", est: [["aneis", "Anéis", "ServAneis", 556, 216], ["barras", "Barras", "ServBarras", 336, 140], ["um", "Só um", "ServUm", 148, 148]], ini: { qual: "RAM" },
        op: [["qual", "seg", "Mostrar", [["CPU", "Processador"], ["RAM", "Memória"], ["GPU", "Vídeo"]], ["um"]]].concat(TEXTO, FUNDO) },
    maquinas: { nome: "Contêineres", secao: "Servidor", icone: "dns", est: [["completo", "Completo", "Maquinas", 656, 470], ["resumo", "Resumido", "MaquinasResumo", 330, 346]], ini: {}, op: COR.concat(TEXTO, FUNDO) },
    discos: { nome: "Placas e disco", secao: "Servidor", icone: "storage", est: [["barras", "Placas e disco", "Discos", 370, 136]], ini: {}, op: TEXTO.concat(FUNDO) },
    grupo: { nome: "Grupo", secao: "", icone: "library_add", est: [["lado", "Passar de lado", "Grupo", 404, 300], ["cima", "Passar para cima", "Grupo", 404, 300], ["juntos", "Juntos", "GrupoJuntos", 656, 230]],
        ini: { membros: [], eixo: "auto", auto: 8, pausa: true, certa: true },
        op: [["membros", "membros", "Widgets do grupo"], ["eixo", "seg", "Posição", [["auto", "Automática"], ["lado", "Lado a lado"], ["pilha", "Um em cima do outro"]], ["juntos"]], ["auto", "seg", "Passar sozinho", [[0, "Não"], [8, "8 s"], [15, "15 s"], [30, "30 s"]], ["lado", "cima"]], ["pausa", "liga", "Parar 20 s quando eu tocar", "", ["lado", "cima"]],
            ["certa", "liga", "Mostrar na hora certa", "Música ao tocar, câmera quando detectar alguém", ["lado", "cima"]]].concat(FUNDO) },
    nativo: { nome: "Widget do Linux", secao: "Linux", icone: "extension", est: [["janela", "Widget do Linux", "Nativo", 320, 300]], ini: { plugin: "", nome: "" }, op: [["canto", "desl", "Cantos arredondados", 0, 48, ""]] },
    // icones soltos
    pasta: { nome: "Pasta", secao: "", icone: "folder", solto: true, est: [["icone", "Pasta", "SoltoPasta", 130, 124]], ini: { nome: "", apps: [] }, op: [] },
    app: { nome: "App", secao: "", icone: "apps", solto: true, est: [["icone", "App", "SoltoApp", 130, 124]], ini: { app: "" }, op: [] },
    link: { nome: "Link", secao: "", icone: "public", solto: true, est: [["icone", "Link", "SoltoLink", 130, 124]], ini: { nome: "", url: "", glifo: "public" }, op: [] },
    aparelho: { nome: "Aparelho", secao: "", icone: "lightbulb", solto: true, est: [["icone", "Aparelho", "SoltoAparelho", 130, 140]], ini: { aparelho: "" }, op: [["aparelho", "aparelho", "Qual aparelho"]] },
    camicone: { nome: "Câmera", secao: "", icone: "videocam", solto: true, est: [["icone", "Câmera", "SoltoCamera", 130, 124]], ini: { camera: "" }, op: [["camera", "camera", "Qual câmera"]] }
}
// Tamanho bom de cada desenho: [menor largura, menor altura, maior largura, maior altura].
// Sobrou espaco: fica no maior e centralizado, sem esticar. Faltou: encolhe tudo por igual. Fora da lista = ocupa o que tiver (video, relogio, janela).
var LIM = { PesqBarra: [230, 54, 1200, 92], PesqAtalhos: [300, 118, 1200, 420], PesqPequeno: [120, 110, 320, 260], VidCartao: [200, 130, 760, 900], ArqCartao: [250, 150, 700, 300], ArqRecentes: [220, 130, 620, 1000], MusPilula: [330, 84, 700, 116], MusVolume: [400, 130, 700, 170], MusCapa: [200, 230, 420, 520], MusCartao: [230, 150, 460, 380],
    LuzBotao: [130, 60, 420, 130], LuzDupla: [130, 110, 900, 760], LuzBrilho: [240, 124, 560, 150], Casa: [200, 130, 1000, 760],
    Alertas: [230, 120, 520, 900], Eventos: [290, 230, 560, 1100], Controles: [280, 200, 520, 340], Bluetooth: [290, 200, 560, 760], Wifi: [290, 200, 560, 760],
    ServAneis: [300, 110, 760, 260], ServBarras: [220, 104, 560, 176], ServUm: [84, 76, 560, 260], Discos: [310, 104, 600, 176], Maquinas: [440, 200, 1000, 1100], MaquinasResumo: [250, 130, 520, 1000],
    RelCartao: [170, 90, 460, 220], RelMes: [240, 220, 460, 420], RelMundo: [330, 100, 640, 170], RelFrase: [220, 110, 700, 320], RelDia: [90, 90, 240, 240] }
function limite(arq, cfg) { var l = LIM[arq] || [40, 40, 9999, 9999], m = cfg && arq.indexOf("Mus") === 0 && arq !== "MusCartao" ? maisAlto(arq, cfg.barras) : 0; return m ? [l[0], l[1] + m, l[2], l[3] + m] : l }
// quanto o player muda de altura com as barras escolhidas (o tamanho base ja conta com uma)
function maisAlto(arq, b) { var n = b === "dois" ? 1 : 0; return arq === "MusPilula" ? n * 24 : arq === "MusVolume" ? (b === "nada" || b === "tempo" ? -34 : 0) : n * 26 }
// dentro de um grupo quem manda no formato e o grupo: o player escolhe o desenho que combina com o espaco
function noGrupo(tipo, arq, w, h) { return tipo === "musica" ? (h >= 150 ? "MusCartao" : "MusPilula") : arq }
function enche(tipo) { return tipo === "camera" || tipo === "nativo" || tipo === "fotos" }
var SECOES = ["Relógio", "Câmeras", "Casa", "Música", "Pesquisa", "Arquivos", "Caixinha", "Servidor", "Linux"]
function estilo(tipo, id) { var t = T[tipo]; if (!t) return null; for (var e of t.est) if (e[0] === id) return e; return t.est[0] }
function completa(tipo, salvo) {
    var t = T[tipo], c = Object.assign({}, BASE, t ? t.ini : {}, salvo || {})
    if (tipo === "relogio" && c.cor === "tema") c.cor = "auto"      // guardado antes de existir a escolha
    if (t && !c.estilo) c.estilo = t.est[0][0]
    if (tipo === "musica" && !c.barras) c.barras = c.estilo === "volume" ? "vol" : "tempo"
    if (t && t.ini.fundoDe && !(salvo && salvo.fundo)) c.fundo = t.ini.fundoDe[c.estilo] || BASE.fundo   // relogio fino nasce sem fundo
    return c }
// o ultimo item de uma opcao, quando e uma lista de nomes de estilo, diz em quais estilos ela aparece
function serve(op, estilo) { var u = op[op.length - 1]; return !(Array.isArray(u) && u.length && typeof u[0] === "string" && op.length > 3) || u.indexOf(estilo) >= 0 }
function solto(tipo) { return !!(T[tipo] && T[tipo].solto) }
// quadradinhos: quantas colunas deixam cada um mais perto de um quadrado
function colunasDe(n, w, h, vao) { var bom = 1, dm = 1e9; for (var c = 1; c <= n; c++) { var l = Math.ceil(n / c), a = (w - (c - 1) * vao) / c, b = (h - (l - 1) * vao) / l; if (a < 40 || b < 40) continue; var d = Math.abs(Math.log(a / b / 1.15)) + (c * l - n) * .35; if (d < dm) { dm = d; bom = c } } return bom }
// ---- grupo "juntos": onde comeca e quanto mede cada um. A conta e a mesma para desenhar e para arrastar a divisa
var VAO = 21, BORDA = 12
function deLado(w, h) { return w > h * 1.3 }
function eixo(cfg, w, h) { return cfg && cfg.eixo === "lado" ? true : cfg && cfg.eixo === "pilha" ? false : deLado(w, h) }
// ---- grupo dentro de grupo: no maximo um dentro do outro. O de fora passa num sentido e o de dentro no outro
function cruza(est, ms) { if (est === "juntos") return ms; var o = est === "cima" ? "lado" : "cima"; return ms.map(m => m.tipo === "grupo" && (m.cfg || {}).estilo !== "juntos" ? Object.assign({}, m, { cfg: Object.assign({}, m.cfg, { estilo: o }) }) : m) }
function dentro(m) { return m && m.tipo === "grupo" ? (m.cfg || {}).membros || [] : [] }
function fundura(m) { return m && m.tipo === "grupo" ? 1 + Math.max(0, ...dentro(m).map(fundura)) : 0 }
function folhas(ms) { return ms.reduce((l, m) => l.concat(m.tipo === "grupo" ? folhas(dentro(m)) : [m]), []) }
function uids(ms) { return ms.reduce((l, m) => l.concat([m.uid], uids(dentro(m))), []) }
// grupo de dentro que ficou vazio some; com um so, vira o proprio widget
function arruma(ms) { return ms.reduce((l, m) => { if (m.tipo !== "grupo") return l.concat([m]); var d = arruma(dentro(m)); if (!d.length) return l; if (d.length === 1) return l.concat([Object.assign({}, d[0], m.peso ? { peso: m.peso } : {})]); return l.concat([Object.assign({}, m, { cfg: Object.assign({}, m.cfg, { membros: d }) })]) }, []) }
// quem estava antes e nao esta mais (grupo tirado inteiro volta inteiro)
function perdidos(antes, ficou) { return antes.reduce((l, m) => { if (m.tipo !== "grupo") return ficou.indexOf(m.uid) < 0 ? l.concat([m]) : l; var tem = ficou.indexOf(m.uid) >= 0 || uids(dentro(m)).some(u => ficou.indexOf(u) >= 0); return l.concat(tem ? perdidos(dentro(m), ficou) : [m]) }, []) }
function nomeDe(m) { if (m.tipo !== "grupo") return (T[m.tipo] || { nome: "Widget" }).nome; var n = folhas([m]).map(x => (T[x.tipo] || { nome: "Widget" }).nome).filter((x, i, l) => l.indexOf(x) === i); return "Grupo: " + n.slice(0, 2).join(" e ") + (n.length > 2 ? "…" : "") }
function peso(m, lado) { if (m.peso > 0) return m.peso; if (m.tipo === "grupo" && m.lw) return lado ? m.lw : m.lh; var c = completa(m.tipo, m.cfg), e = estilo(m.tipo, c.estilo); return (e ? Math.min(420, lado ? e[3] : e[4]) : 100) * (m.tipo === "relogio" ? c.texto / 100 : 1) }
function partilha(ms, lado, total, pesos) {
    var l = pesos && pesos.length === ms.length ? pesos : ms.map(m => peso(m, lado)), soma = l.reduce((a, b) => a + b, 0) || 1, livre = Math.max(1, total - 2 * BORDA - (ms.length - 1) * VAO), x = BORDA
    return l.map(q => { var t = q / soma * livre, i = x; x += t + VAO; return [i, t] }) }
// mudou de estilo: fica o tamanho que a pessoa deu; so entra nos limites do desenho novo. Quem nunca mexeu recebe o de fabrica
function tamanhoPara(tipo, de, para, tam, cfg) {
    var a = estilo(tipo, de), b = estilo(tipo, para), l = limite(b[2], cfg)
    if (Math.abs(tam[0] - a[3]) < 3 && Math.abs(tam[1] - a[4]) < 3) return [b[3], b[4]]
    return [Math.max(l[0], Math.min(l[2], tam[0])), Math.max(l[1], Math.min(l[3], tam[1]))] }
