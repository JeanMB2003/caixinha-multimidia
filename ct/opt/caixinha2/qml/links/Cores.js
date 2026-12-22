.pragma library
// letra = o quadradinho com a inicial; os outros vieram da 1.0
var ICONES = [["", "#1E88E5"], ["public", "#1E88E5"], ["smart_display", "#E62117"], ["dns", "#13A0D0"], ["home", "#0E9BC4"], ["videocam", "#00897B"], ["storage", "#D96A00"], ["router", "#5B6B8C"], ["dashboard", "#7B3FE4"],
    ["forum", "#F4511E"], ["group", "#3B5998"], ["code", "#455A64"], ["cloud", "#0288D1"], ["shopping_cart", "#388E3C"], ["mail", "#C62828"], ["settings", "#546E7A"], ["star", "#E08E0B"]]
var CORES = ["#E62117", "#F4511E", "#D96A00", "#388E3C", "#00897B", "#0288D1", "#1E88E5", "#3B5998", "#7B3FE4", "#B2387E", "#455A64"]
function cor(d) { if (d.cor) return d.cor; if (d.glifo && d.glifo !== "public") { for (var i of ICONES) if (i[0] === d.glifo) return i[1] } var n = 0, t = d.url || d.nome || ""; for (var k = 0; k < t.length; k++) n = (n * 31 + t.charCodeAt(k)) % 997; return CORES[n % CORES.length] }
function site(u) { return String(u || "").replace(/^https?:\/\/(www\.)?/, "").split("/")[0] }
