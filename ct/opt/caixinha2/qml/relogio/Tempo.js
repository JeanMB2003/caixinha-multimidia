.pragma library
function dois(n) { return ("0" + n).slice(-2) }
function conta(s) { s = Math.max(0, Math.ceil(s)); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return (h ? h + ":" : "") + dois(m) + ":" + dois(s % 60) }
function crono(s) { var h = Math.floor(s / 3600); return (h ? h + ":" : "") + dois(Math.floor(s % 3600 / 60)) + ":" + dois(Math.floor(s % 60)) }
function cent(s) { return dois(Math.floor(s * 100 % 100)) }
function resta(t, agora) { return t.fim ? t.fim - agora / 1000 : t.resta }
function dura(s) { var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), g = s % 60; return [h ? h + " h" : "", m ? m + " min" : "", g ? g + " s" : ""].filter(x => x).join(" ") }
function dias(l) { var k = l.join(""); return !k ? "uma vez" : k === "0123456" ? "todos os dias" : k === "01234" ? "seg. a sex." : k === "56" ? "sáb. e dom." : l.map(d => ["seg.", "ter.", "qua.", "qui.", "sex.", "sáb.", "dom."][d]).join(" ") }
function primeiro(l) { return l.find(t => t.fim) || null }
