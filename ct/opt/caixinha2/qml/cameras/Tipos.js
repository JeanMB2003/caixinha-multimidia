.pragma library
// os quatro grupos de evento: chave, icone, nome no plural, cor (a mesma na linha do tempo, na lista e na faixa)
var T = [["pessoa", "person", "Pessoas", "#FFC067"], ["carro", "directions_car", "Carros", "#8FB4FF"], ["bicho", "pets", "Animais", "#7BE0A6"], ["outro", "two_wheeler", "Outros", "#D9A3F5"]]
var COR = { pessoa: "#FFC067", carro: "#8FB4FF", bicho: "#7BE0A6", outro: "#D9A3F5" }
var DIA = 86400
function dois(n) { n = Math.floor(n); return (n < 10 ? "0" : "") + n }
function agora() { return Date.now() / 1000 }
function zera(s) { var d = new Date(s * 1000); d.setHours(0, 0, 0, 0); return d.getTime() / 1000 }
function somaDias(d0, n) { var d = new Date(d0 * 1000); d.setDate(d.getDate() + n); return d.getTime() / 1000 }
function hm(s, seg) { var d = new Date(s * 1000); return dois(d.getHours()) + ":" + dois(d.getMinutes()) + (seg ? ":" + dois(d.getSeconds()) : "") }
function dura(e) { var s = Math.max(1, Math.round((e.f || agora()) - e.t)); return !e.f && agora() - e.t < 900 ? "agora" : s < 60 ? s + " s" : Math.floor(s / 60) + " min" + (s % 60 ? " " + s % 60 + " s" : "") }
function dia(d0) { var h = zera(agora()); if (d0 === h) return "Hoje"; if (d0 === somaDias(h, -1)) return "Ontem"
    var d = new Date(d0 * 1000); return ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"][d.getDay()] + ", " + dois(d.getDate()) + "/" + dois(d.getMonth() + 1) }
// de quanto em quanto tempo sai uma hora escrita embaixo da linha
function passo(n, larg) { var ps = [60, 120, 300, 600, 900, 1800, 3600, 7200, 10800, 21600], m = Math.max(3, larg / 95); for (var p of ps) if (n / p <= m) return p; return 21600 }
