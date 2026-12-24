.pragma library
// o que a tela sabe sobre cada tipo e cada opcao. Recurso novo do motor aparece sozinho; aqui so se escolhe nome bonito, icone e lugar

var TIPOS = { int: ["Interruptor", "toggle_on", "#3b86dc", "De 1 a 8 teclas"], lam: ["Lâmpada", "lightbulb", "#c98a0c", "Brilho, tom e cor"], tom: ["Tomada", "power", "#149a72", "Liga e mostra o consumo"],
    cor: ["Cortina", "blinds", "#8a5bd6", "Abre, para e fecha"], cam: ["Câmera", "videocam", "#c2527a", "Gira, luz e sirene"], out: ["Outro", "tune", "#5F6B8A", "Escolher na mão"] }
function tipo(t) { return TIPOS[t] || TIPOS.out }

var OK = "#37C978", ATENCAO = "#E0A21A", ERRO = "#E5534B", ESPERA = "#66FFFFFF"

// camera: quadros grandes ao lado do controle
var CAM_ORDEM = ["138", "159", "105"]      // da esquerda para a direita. O JavaScript poria os numeros em ordem
var CAM_QUADROS = { "138": ["flashlight_on", "Holofote"], "159": ["campaign", "Sirene"], "105": ["visibility_off", "Privado"] }
// camera: linhas que abrem um painel. Opcao que nao esta em nenhum grupo cai em "Mais opções"
var CAM_GRUPOS = [ { nome: "Imagem", icone: "image", cor: "#3b86dc", dps: ["124", "103", "104", "188"] },
    { nome: "Alertas", icone: "notifications", cor: "#c98a0c", dps: ["134", "106", "139", "161"] },
    { nome: "Volume da sirene", icone: "volume_up", cor: "#149a72", dps: ["160"] },
    { nome: "Mais opções", icone: "tune", cor: "#5F6B8A", dps: null } ]
// nome e valores em portugues simples; sem linha aqui, vale o que o motor mandou
var CAM_TEXTOS = {
    "124": { nome: "De noite", valores: { auto: "Automático", ir_mode: "Preto e branco", color_mode: "Em cores" }, resumo: v => "Noite: " + v.toLowerCase() },
    "103": { nome: "Virar a imagem", sub: "Para câmera de cabeça para baixo", resumo: v => v ? "Virada" : "" },
    "104": { nome: "Data e hora na imagem", resumo: v => "" },
    "188": { nome: "Se a imagem piscar com a luz acesa", valores: { "0": "Não mexer", "1": "Ajuste 1", "2": "Ajuste 2" }, resumo: v => "" },
    "134": { nome: "Perceber movimento", resumo: v => v ? "Movimento" : "" },
    "106": { nome: "Sensibilidade", resumo: v => "" },
    "139": { nome: "Perceber som", resumo: v => v ? "Som" : "" },
    "161": { nome: "Seguir quem passa", sub: "A câmera gira sozinha", resumo: v => v ? "Seguir quem passa" : "" },
    "160": { nome: "Volume da sirene", resumo: v => v + "%" } }

function camGrupos(opcoes) {
    const postas = Object.keys(CAM_QUADROS).concat(...CAM_GRUPOS.map(g => g.dps || []))
    return CAM_GRUPOS.map(g => ({ nome: g.nome, icone: g.icone, cor: g.cor, opcoes: g.dps ? g.dps.map(d => opcoes.find(o => o.dp === d)).filter(o => !!o) : opcoes.filter(o => postas.indexOf(o.dp) < 0) })).filter(g => g.opcoes.length > 0)
}
function opNome(o) { return (CAM_TEXTOS[o.dp] || {}).nome || o.nome || "" }
function opSub(o) { return (CAM_TEXTOS[o.dp] || {}).sub || "" }
function opValores(o) { const t = (CAM_TEXTOS[o.dp] || {}).valores || {}; return (o.opcoes || []).map(x => [x[0], t[x[0]] || x[1]]) }
function resumo(opcoes) {
    const l = opcoes.map(o => { const t = CAM_TEXTOS[o.dp], x = o.k === "escolhe" ? (opValores(o).find(p => p[0] === o.v) || ["", ""])[1] : o.v
        return t && t.resumo ? t.resumo(x) : o.v === true ? o.nome : "" }).filter(s => !!s)
    if (l.length) return l.join(", ")
    return opcoes.some(o => o.k === "liga") ? "Tudo desligado" : "Toque para ver"
}

// teclas que a casa usa. Com o aparelho fora do ar o motor nao manda as funcoes: valem as luzes que ele guardou
function teclas(a) {
    const f = (a.funcoes || []).filter(f => f.tecla)
    return (f.length ? f : (a.luzes || []).filter(l => l.dp)).filter(t => t.uso !== "nao")
}
function todasTeclas(a) { return (a.funcoes || []).filter(f => f.tecla) }
// cada tecla com nome proprio, ou um nome so para o aparelho inteiro
function varias(a) { return a.tipo === "out" || (a.tipo === "int" || a.tipo === "tom") && Math.max(todasTeclas(a).length, (a.luzes || []).length) > 1 }
function luzDe(a, dp) { return (a.luzes || []).find(l => l.dp === dp) || {} }
function unica(a) { return !varias(a) && (a.luzes || []).length === 1 ? a.luzes[0] : a }
// no quadro, a tecla sem nome vira so "Tecla 2": o nome do aparelho ja esta em cima
function nomeTecla(a, q) {
    const n = luzDe(a, q.dp).nome || q.nome || "", p = (a.nome || "") + " "
    return a.nome && n.indexOf(p) === 0 && /^(tecla|função) \d+$/i.test(n.slice(p.length)) ? n.charAt(p.length).toUpperCase() + n.slice(p.length + 1) : n
}
function deFabrica(n) { return /^(Tecla|Função) \d+$|^Ligar$/.test(n || "") }

// o estado, do jeito que a pessoa fala
function fora(a) { return !a.ligado && /^(Fora da rede|A chave|Não respondeu)/.test(a.texto || "") }
function estado(a) {
    const t = a.texto || ""
    if (a.ligado) return { cor: OK, texto: "Respondendo" }
    if (/^Fora da rede/.test(t)) return { cor: ERRO, texto: "Fora do ar" }
    if (/^A chave/.test(t)) return { cor: ERRO, texto: "Precisa parear de novo" }
    if (/^Não respondeu/.test(t)) return { cor: ERRO, texto: "Sem resposta" }
    if (/^Toque para ver/.test(t)) return { cor: ESPERA, texto: "Em repouso" }
    return { cor: ESPERA, texto: "Procurando…" }
}
function acesas(ts) { const n = ts.filter(t => t.v === true).length; return n ? n + (n > 1 ? " ligadas" : " ligada") : "tudo desligado" }
function contaTeclas(n) { return n + (n === 1 ? " tecla" : " teclas") }
function descobriu(a) {
    const n = todasTeclas(a).length
    return a.tipo === "int" && n ? "É um interruptor de " + contaTeclas(n) : ({ int: "É um interruptor", lam: "É uma lâmpada", tom: "É uma tomada", cor: "É uma cortina", cam: "É uma câmera" })[a.tipo] || "É outro tipo de aparelho"
}
function limpo(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\s+/g, " ").trim() }
