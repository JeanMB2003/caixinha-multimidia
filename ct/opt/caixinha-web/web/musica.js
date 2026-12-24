'use strict';
// Buscar musica: a mesma busca do YT Music que a telinha usa. A musica toca na caixinha, nao aqui.
const M = { q: '', vez: 0, rel: 0 }, buscasJa = () => { try { return JSON.parse(localStorage.getItem('buscasMus') || '[]').filter((x) => typeof x === 'string').slice(0, 8); } catch { return []; } };
function abreMusica(q = '') {
  cobre(`<div class="cartao dialogo largo2" role="dialog" aria-label="Buscar música" id="dmus"><h2 class="comlapis"><span>Buscar música</span><button class="red fecha" aria-label="Fechar">${ic('close')}</button></h2><form class="busca"><label>${ic('search')}<input type="search" maxlength="80" placeholder="Música, artista ou letra" aria-label="Música, artista ou letra" autocomplete="off" enterkeyhint="search"></label></form><div class="fichas" id="mja"></div><div class="lista" id="mres"></div>
    <div class="linha" id="magora"><span><b></b><small></small></span><button class="red" data-mus="Previous" aria-label="Anterior">${ic('skip_previous')}</button><button class="red forte" data-mus="PlayPause" aria-label="Tocar ou pausar"><i class="toca"></i></button><button class="red" data-mus="Next" aria-label="Próxima">${ic('skip_next')}</button></div><button class="largo" id="mla">${ic('tv')}Abrir o YT Music na tela da caixinha</button></div>`);
  const d = $('#dmus'), c = $('input', d); $('form', d).onsubmit = (e) => { e.preventDefault(); if (c.value.trim()) buscaMus(c.value); c.blur(); }; $('#mla').onclick = () => abreLa('ytmusic'); recentes(); veTocando();
  $('#mja').onclick = (e) => { const b = e.target.closest('[data-q]'); if (b) buscaMus(b.dataset.q); };
  $('#mres').onclick = (e) => { const b = e.target.closest('[data-toca],[data-fila]'); if (!b) return; const ja = 'toca' in b.dataset, n = b.closest('.it').dataset.n; b.disabled = true; manda(ja ? 'tocamus' : 'filamus', { id: b.dataset.toca || b.dataset.fila }).then((foi) => { b.disabled = false; if (foi) avisa(ja ? `Pedido enviado: ${n}` : `Na fila: ${n}`); }); };
  if (q) buscaMus(q); else c.focus();
}
function recentes() { const l = buscasJa(); if ($('#mja')) $('#mja').innerHTML = l.map((q) => `<button class="ficha" data-q="${esc(q)}">${ic('history')}${esc(q)}</button>`).join(''); }
async function buscaMus(q) {
  q = q.trim().replace(/\s+/g, ' ').slice(0, 80); const vez = ++M.vez, r = $('#mres'), diz = (t) => { if (r.isConnected && vez === M.vez) r.innerHTML = `<p class="nada">${esc(t)}</p>`; }, vivo = () => vez === M.vez && r.isConnected; $('#dmus input').value = q; diz('Buscando…');
  try {
    await api('buscamus', { q }); const ate = Date.now() + 70000; let abrindo = false;
    while (vivo() && Date.now() < ate) {
      const a = await api('achados?q=' + encodeURIComponent(q)); if (!vivo()) return;
      if (a.erro) return diz(a.erro); if (a.abrindo && !abrindo) { abrindo = true; diz('Abrindo o YT Music na caixinha. Leva uns segundos…'); }
      if (a.itens && !a.abrindo) {
        if (!a.itens.length) return diz('Nada encontrado');
        try { localStorage.setItem('buscasMus', JSON.stringify([q, ...buscasJa().filter((x) => x !== q)].slice(0, 8))); } catch { /* sem espaco: so nao lembra */ } recentes();
        r.innerHTML = a.itens.map((x) => `<div class="it" data-n="${esc(x.t)}"><span><b>${esc(x.t)}</b><small>${esc(x.a)}</small></span><button class="red" data-fila="${esc(x.id)}" aria-label="Pôr ${esc(x.t)} no fim da fila">${ic('playlist_add')}</button><button class="red forte" data-toca="${esc(x.id)}" aria-label="Tocar ${esc(x.t)} agora">${ic('play_arrow')}</button></div>`).join(''); r.scrollTop = 0; return;
      }
      await new Promise((ok) => setTimeout(ok, 500));
    }
    diz('O YT Music não respondeu. Tente de novo.');
  } catch (e) { diz(e instanceof TypeError ? 'Sem conexão com a caixinha' : e.message); }
}
function veTocando() { const a = $('#magora'); if (!a) return; const m = E.d && E.d.musica; $('b', a).textContent = m && m.titulo ? m.titulo : 'Nada tocando'; $('small', a).textContent = m && m.titulo ? m.artista : 'na caixinha'; $('.toca', a).textContent = m && m.tocando ? 'pause' : 'play_arrow'; for (const b of $$('button', a)) b.disabled = !m; }
document.addEventListener('click', (e) => { if (e.target.closest('[data-buscamus]')) abreMusica(); });
