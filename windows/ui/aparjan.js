// A janela por cima da Casa: um aparelho de perto, os ajustes dele e o cadastro. Uma página por vez, sempre do mesmo tamanho.
// PAG[nome] = { chave(dados), faz(dados) }: faz devolve { t, s, dir, corpo, pe, volta }; só redesenha quando a chave muda
const PAG = {};
const Jan = {
  d: null, p: [],
  abre(n, a = {}) {
    if (!this.d) { const d = el('dialog', { class: 'pergunta janap' }); d.oncancel = (e) => { e.preventDefault(); this.volta(); }; let baixo = null; d.onpointerdown = (e) => { baixo = e.target; }; d.onclick = (e) => { if (e.target === d && baixo === d) this.fecha(); }; this.d = d; document.body.append(d); d.showModal(); }
    this.p = [[n, a]]; this.pinta(true); leApar();
  },
  vai(n, a = {}) { this.p.push([n, a]); this.pinta(true); },
  troca(n, a = {}) { this.p[this.p.length - 1] = [n, a]; this.pinta(true); },
  volta() { if (this.sobe && this.sobe()) return; if (this.pg && this.pg.volta) return this.pg.volta(); this.p.pop(); if (this.p.length) this.pinta(true); else this.fecha(); },
  fecha() { const d = this.d; if (!d) return; this.limpa(); this.d = null; this.p = []; d.close(); d.remove(); if (this.cadastro) { this.cadastro = false; app.aparelhosFaz({ faz: 'cancela' }).catch(() => {}); } },
  limpa() { if (this.fim) this.fim(); this.fim = this.sobe = null; },
  topo() { return this.p[this.p.length - 1]; },
  novidade() { if (!this.d) return; const [n, a] = this.topo(), k = JSON.stringify(PAG[n].chave ? PAG[n].chave(a) : ''); if (k !== this.k) this.pinta(false); },
  pinta(nova) {
    if (!this.d) return; const [n, a] = this.topo(), foco = !nova && this.d.contains(document.activeElement) ? document.activeElement : null, rot = foco && foco.getAttribute('aria-label'), sel = foco && foco.selectionStart, rola = nova ? 0 : this.d.querySelector('.janc')?.scrollTop || 0;
    this.limpa(); this.k = JSON.stringify(PAG[n].chave ? PAG[n].chave(a) : ''); const x = (this.pg = PAG[n].faz(a)); if (!x || !this.d) return; // a página pode ter mandado para outra
    const s = el('span', { class: 'sub' }), t = el('h2', { class: 'titd' }, x.t), c = el('div', { class: 'janc pilha' }, x.corpo), v = botao('volta', 'Voltar', () => this.volta()); v.hidden = this.p.length < 2 && !x.volta; if (x.s) s.append(x.s);
    this.d.setAttribute('aria-label', x.t); this.d.replaceChildren(el('div', { class: 'linha janl' }, v, el('div', { class: 'cresce' }, t, s), x.dir || null, botao('x', 'Fechar', () => this.fecha())), c, ...(x.pe && x.pe.filter(Boolean).length ? [el('div', { class: 'linha janpe' }, x.pe)] : []));
    this.fim = x.fim || null; this.sobe = x.sobe || null; if (x.pronta) x.pronta({ t, s, v }); c.scrollTop = rola;
    if (rot) { const e = [...this.d.querySelectorAll('input,button,select')].find((y) => y.getAttribute('aria-label') === rot); if (e) { e.focus(); if (sel !== null && sel !== undefined && e.type === 'text') e.setSelectionRange(sel, sel); } } else if (nova) { const e = this.d.querySelector('input[data-foco]'); if (e) e.focus(); else if (document.activeElement) document.activeElement.blur(); }
  },
};
// ---- peças das páginas
const lin = (ic, cor, a, b, f, ...r) => el(f ? 'button' : 'div', { ...(f ? { type: 'button', onclick: f } : {}), class: 'serv' + (f ? '' : ' parado1') }, bola(ic, '', cor), dois(a, b || ''), r, f ? icone('chev', 18) : null);
const grupoJ = (t, ...l) => [t ? el('h3', {}, t) : null, el('div', { class: 'cartao grupos' }, l)];
const passosJ = (n, de) => el('div', { class: 'passosj', 'aria-hidden': 'true' }, Array.from({ length: de }, (_, i) => el('i', { class: i < n ? 'on' : '' })));
const vazioJ = (ic, cor, a, b, ...r) => el('div', { class: 'vazioj' }, bola(ic, 'gde', cor), el('h2', {}, a), el('span', { class: 'sub' }, b), r);
const campoJ = (rot, o, k, dica, { max = 40, foco, aoEnter } = {}) => { const i = el('input', { type: 'text', 'aria-label': rot, placeholder: dica || '', maxlength: max, value: o[k] || '', autocomplete: 'off', spellcheck: 'false', ...(foco ? { 'data-foco': '' } : {}) }); i.oninput = () => { o[k] = i.value; if (o.mudou) o.mudou(); }; i.onkeydown = (e) => { if (e.key === 'Enter' && aoEnter) aoEnter(); }; return el('label', { class: 'pilha junta' }, el('span', { class: 'sub' }, rot), i); };
const marcaJ = (on, um) => el('span', { class: 'marcaj' + (um ? ' um' : '') + (on ? ' on' : '') }, icone('check', 16));
const recadoJ = (ic, a, b, classe = '') => el('div', { class: 'avisoap ' + classe, role: 'status' }, icone(ic, 22), dois(a, b));
// um botão que só vale depois da resposta: fica apagado enquanto a caixinha faz
const acaoJ = (txt, f, forte) => { const b = bt(txt, async () => { b.disabled = true; try { await f(); } finally { if (b.isConnected) b.disabled = false; } }, null, forte); return b; };
// segue um aparelho da Casa mesmo se a tela de trás for redesenhada
function segueCasa(no, id, f) { Casa.liga(id, f); const r = setInterval(() => { if (!no.isConnected) { clearInterval(r); (Casa.quadros.get(id) || new Set()).delete(f); } else if (!(Casa.quadros.get(id) || new Set()).has(f)) Casa.liga(id, f); }, 1000); return no; }
// o aparelho só fica acordado enquanto alguém olha
function mantemAp(ref) { const um = () => app.aparelhosFaz({ faz: 'olha', ref }).catch(() => {}); um(); const r = setInterval(um, 25000); return () => clearInterval(r); }
