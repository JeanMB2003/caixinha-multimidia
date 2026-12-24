.pragma library
// tudo o que o app escreve sobre o que o Quiron fez e sobre as partes dele
var PARTES = [["ouvir", "mic", "#5b4bc4", "Ouvir"], ["entender", "chat", "#3b86dc", "Entender"], ["pensar", "psychology", "#8a5bd6", "Pensar"], ["tela", "bolt", "#c98a0c", "Fazer"], ["falar", "volume_up", "#149a72", "Falar"]]
var SOBRE = { ouvir: "Escuta “Hey Quíron”", entender: "Pedidos do dia a dia, na hora", pensar: "Conversas e perguntas", tela: "Luzes, música, tela e câmera", falar: "Sai na caixa de som" }
var PAROU = { ouvir: ["A parte de ouvir parou", "Escrever aqui continua funcionando."], pensar: ["A parte de pensar parou", "Pedidos do dia a dia, como luz e música, continuam."],
    tela: ["A parte de fazer parou", "Ele ainda conversa, mas não mexe na música nem na tela."], falar: ["A parte de falar parou", "As respostas continuam aparecendo escritas."], luzes: ["As luzes não estão respondendo", "Conversas, música e tela continuam."] }
// quem a IA e: [campo, icone, cor, nome, dica, explicacao, tamanho]
var QUEM = [["nome", "badge", "#5b4bc4", "Nome", "Quíron", "Para chamar, continua sendo “Hey Quíron”.", 24],
    ["jeito", "face", "#c2527a", "Jeito", "Exemplo: uma companhia calma e divertida, que fala de um jeito simples", "Muda as conversas e as pesquisas. Respostas prontas, como “Acendi a luz”, continuam iguais.", 300],
    ["faz", "flag", "#149a72", "O que faz", "Exemplo: ajuda a família no dia a dia e tira dúvidas das crianças", "É o objetivo dele. Não dá acesso a nada novo na casa.", 300],
    ["regras", "list_alt", "#c98a0c", "Instruções", "Exemplo: responda em uma frase só e não use gírias", "Não escreva senhas: isto pode ser falado em voz alta. A hora e a data ele já sabe.", 500]]
var IDEIAS = ["acende a luz da cozinha", "toca Evidências", "quanto tempo cozinha um ovo?"]

function limpo(x) { return x === true || x === false || x === null || x === undefined ? "" : String(x).replace(/_/g, " ") }
function grau(v) { v = limpo(v); return v[0] === "+" ? "mais " + v.slice(1) : v[0] === "-" ? "menos " + v.slice(1) : v }
// "Teto (Cozinha): acesa". Nome que a tela nao conhece ainda aparece, sem os numeros internos
function oque(f) {
    var a = f.args || {}
    switch (f.nome) {
    case "luz": return (a.nome || "Luz") + ": " + (f.ok ? (a.ligar ? "acesa" : "apagada") + (f.nada ? ", como já estava" : "") : a.ligar ? "acender" : "apagar")
    case "tocar_musica": return "Música: " + limpo(a.busca)
    case "controlar_musica": return "Música: " + limpo(a.acao)
    case "mudar_volume": return "Volume: " + grau(a.valor)
    case "abrir_app": return "Abrir: " + limpo(a.nome)
    case "saida_de_som": return "Caixa de som: " + (limpo(a.aparelho) || limpo(a.quer))
    case "mover_camera": return "Câmera: " + limpo(a.posicao)
    case "girar_camera": return "Câmera: girar para " + limpo(a.lado)
    case "opcao_camera": return "Câmera: " + [limpo(a.opcao), limpo(a.valor)].filter(x => x).join(", ")
    case "opcao_luz": return "Luz: " + [limpo(a.o_que), grau(a.valor)].filter(x => x).join(", ")
    case "ajustar": return "Caixinha: " + [limpo(a.o_que), grau(a.valor)].filter(x => x).join(", ")
    case "perguntar": return "Consultei: " + limpo(a.o_que)
    }
    return limpo(f.nome) }
function feito(f) { return f.ensaio ? "Faria: " + oque(f).charAt(0).toLowerCase() + oque(f).slice(1) : f.ok ? oque(f) : "Não deu. " + oque(f) }
function tempo(t) { var s = 0; for (var k in t || {}) s += t[k] || 0; return (s / 1000).toFixed(1).replace(".", ",") + " s" }
