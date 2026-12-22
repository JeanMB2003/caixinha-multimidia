.pragma library
function dois(n) { return ("0" + n).slice(-2) }
function hora(d, h24) { return h24 ? dois(d.getHours()) : String(d.getHours() % 12 || 12) }
function hm(d, h24) { return hora(d, h24) + ":" + dois(d.getMinutes()) }
var DIAS = ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"]
var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
function curta(d) { return DIAS[d.getDay()] + "., " + d.getDate() + " de " + MESES[d.getMonth()].slice(0, 3) + "." }
var N = ["zero", "uma", "duas", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
function num(n, masc) { var u = masc ? { 1: "um", 2: "dois" } : {}; var p = x => u[x] || N[x]
    if (n < 20) return p(n); var d = ["", "", "vinte", "trinta", "quarenta", "cinquenta"][Math.floor(n / 10)]; return n % 10 ? d + " e " + p(n % 10) : d }
