.pragma library
// as que ja vem com o assistente. O que nao esta aqui foi treinado em casa e aparece primeiro
var PRONTAS = ["alexa", "choo choo homie", "hey home assistant", "hey jarvis", "hey morgan", "hey mycroft", "hey rhasspy", "ok nabu", "okay nabu", "okay computer", "hey luna"]
function nome(o) { if (o === "no_wake_word") return "Nenhuma"; var s = o.replace(/^.* - /, "").replace(" (OWW)", "").replace(/_/g, " "); return s.charAt(0).toUpperCase() + s.slice(1) }
function chave(o) { return nome(o).toLowerCase().replace(/^okay /, "ok ") }
// a mesma palavra em dois modelos vira uma linha so; vale a que esta em uso
function lista(ops, atual) {
    var v = {}, r = []
    for (var o of ops) { if (o === "no_wake_word") continue; var c = chave(o); if (v[c] === undefined) { v[c] = r.length; r.push(o) } else if (o === atual) r[v[c]] = o }
    return r }
function sua(o) { return PRONTAS.indexOf(nome(o).toLowerCase()) < 0 }
