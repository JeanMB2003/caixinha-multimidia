.pragma library
// ha uma lista que rola embaixo do mouse? (a roda e dela, e nao da pagina)
function sob(o, de, x, y) {
    if (!o || !o.visible) return false
    if (o.contentHeight !== undefined && o.flickableDirection !== undefined && o.contentHeight > o.height + 2 && o.orientation !== 1 && o.contains(o.mapFromItem(de, x, y))) return true      // 1 = de lado
    for (var c of o.children) if (sob(c, de, x, y)) return true
    return false
}
