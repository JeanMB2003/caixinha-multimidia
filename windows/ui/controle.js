// Segunda tela: a tela da caixinha na janela, os três modos e a página de ajustes
const MODS = [[1, 'Ctrl'], [2, 'Shift'], [4, 'Alt'], [8, 'Win']];
const nomeTecla = (vk) => (vk >= 112 && vk <= 135 ? 'F' + (vk - 111) : vk >= 48 && vk <= 90 ? String.fromCharCode(vk) : 'Tecla ' + vk);
const teclas = ([m, vk]) => el('span', { class: 'teclas' }, [...MODS.filter(([b]) => m & b).map(([, l]) => l), nomeTecla(vk)].map((l) => el('kbd', {}, l)));
const LADOS = [['esquerda', 'À esquerda'], ['direita', 'À direita'], ['cima', 'Em cima'], ['baixo', 'Embaixo']];
const nomeLado = () => (LADOS.find(([k]) => k === est.config.controle.lado) || LADOS[1])[1].toLowerCase();
const poeCtl = (x) => mudaEDesenha({ controle: x });

function telaViva() {
  const marca = el('span', { class: 'etiqueta espera' }, 'Abrindo'), t = new TelaCx((e, txt) => { marca.classList.toggle('espera', e !== 'ao-vivo'); const d = e === 'ao-vivo' && t.digitando; marca.classList.toggle('digita', !!d); marca.textContent = d ? 'Digitando na caixinha' : e === 'ao-vivo' ? 'Ao vivo' : e === 'caiu' ? txt : 'Abrindo'; });
  tocadores.push(t); let q;
  return el('section', { class: 'cartao' }, el('div', { class: 'linha' }, el('h2', { class: 'cresce' }, 'Tela ao vivo'), marca, botao('pip', 'Soltar em uma janela', () => app.telaJanela(true).catch(falha)), botao('full', 'Tela cheia', () => (document.fullscreenElement ? document.exitFullscreen() : q.requestFullscreen()))),
    (q = el('div', { class: 'moldura' }, t.c)), modos(), el('span', { class: 'sub' }, 'Clique na imagem para tocar. Depois é só digitar: o teclado escreve lá até você clicar fora.'));
}
function modos() {
  const m = est.ctl.modo, f = (k) => () => { if (k !== est.ctl.modo) app.ctlVai(k).catch(falha); };
  return el('div', { class: 'segmentos', 'data-ctl': 'modos', role: 'group', 'aria-label': 'Onde ficam o teclado e o mouse' }, [['pc', 'tela', 'PC'], ['teclado', 'tecl', 'Só teclado'], ['tudo', 'mouse', 'Mouse e teclado']].map(([k, i, l]) => el('button', { type: 'button', 'aria-pressed': String(m === k), onclick: f(k) }, icone(i, 18), l)));
}
const chaveBorda = () => { const c = est.config.controle; return item('mouse', 'Passar pela borda', c.ligada ? 'Encoste o mouse na borda ' + ({ esquerda: 'esquerda', direita: 'direita', cima: 'de cima', baixo: 'de baixo' }[c.lado] || 'direita') + ' do PC' : 'Desligado: use os atalhos', seletor(c.ligada, 'Passar pela borda', () => poeCtl({ ligada: !c.ligada }))); };
const segunda = () => { const c = est.config.controle; return grupo('cx:segunda', 'Teclado e mouse', c.ligada ? 'Pela borda e por atalho' : 'Por atalho', () => el('div', { class: 'pilha' },
  el('div', { class: 'linha quebra' }, el('span', { class: 'cresce' }, 'Mouse e teclado'), teclas(c.mouse)), el('div', { class: 'linha quebra' }, el('span', { class: 'cresce' }, 'Só o teclado'), teclas(c.teclado)), el('div', { class: 'linha quebra' }, el('span', { class: 'cresce' }, 'Ligar ou desligar a borda'), teclas(c.borda)),
  chaveBorda(), bt('Mais opções', () => vai('controle'), 'gear'))); };
function pintaCtl() { const v = document.querySelector('[data-ctl=modos]'); if (v) v.replaceWith(modos()); }

let gravando = null;
function gravaAtalho(qual) {
  if (gravando) return gravando(); const alvo = document.querySelector(`[data-atalho=${qual}]`); alvo.replaceChildren(el('span', { class: 'sub' }, 'Aperte o atalho novo…'));
  const fim = (x) => { document.removeEventListener('keydown', f, true); gravando = null; if (x) poeCtl({ [qual]: x }); else desenha(); };
  const f = (e) => { e.preventDefault(); e.stopPropagation(); if (e.key === 'Escape') return fim(); if ([16, 17, 18, 91, 92].includes(e.keyCode)) return; const m = (e.ctrlKey ? 1 : 0) + (e.shiftKey ? 2 : 0) + (e.altKey ? 4 : 0) + (e.metaKey ? 8 : 0);
    if (!m && !(e.keyCode >= 112 && e.keyCode <= 135)) return recado('Use junto com Ctrl, Shift ou Alt.'); if (['mouse', 'teclado', 'borda'].some((q) => { const o = est.config.controle[q]; return q !== qual && o[0] === m && o[1] === e.keyCode; })) return recado('Esse já é de outro atalho daqui.'); fim([m, e.keyCode]); };
  gravando = fim; document.addEventListener('keydown', f, true);
}
function controleTela(m) {
  const c = est.config.controle, k = est.ctl, ok = est.cx.estado === 'conectada', ch = (n, a, b, x) => item(n, a, b, seletor(c[x], a, () => poeCtl({ [x]: !c[x] })));
  const at = (q, n, a, b) => el('div', { class: 'linha quebra' }, bola(n), dois(a, b), el('span', { 'data-atalho': q }, teclas(c[q])), bt('Trocar', () => gravaAtalho(q)));
  const texto = el('input', { type: 'text', class: 'cresce', placeholder: 'Texto para escrever na caixinha', 'aria-label': 'Texto para escrever na caixinha' }), manda = async () => { if (!texto.value) return; try { await app.ctlEscreve(texto.value); texto.value = ''; } catch (e) { falha(e); } }; texto.onkeydown = (e) => { if (e.key === 'Enter') manda(); };
  const velho = el('div', { hidden: true });
  const usando = { pc: 'Agora: no PC', teclado: 'Agora: o teclado está na caixinha', tudo: 'Agora: o mouse e o teclado estão na caixinha' }[k.modo];
  m.append(titulo('Teclado e mouse', 'Use os deste PC na caixinha', bt('Voltar à Caixinha', () => vai('caixinha'), 'left')), velho,
    el('div', { class: 'colunas' }, el('div', { class: 'larga' },
      cartao(el('h2', {}, 'Por atalho'), el('span', { class: k.erro || !ok ? 'erro' : 'sub' }, !ok ? est.cx.detalhe || 'Sem conexão com a caixinha' : k.erro || usando), at('mouse', 'mouse', 'Mouse e teclado', 'Os dois vão para a caixinha'), at('teclado', 'tecl', 'Só o teclado', 'O mouse continua no PC'), el('span', { class: 'sub' }, 'Aperte de novo para voltar ao PC. Funciona sempre que a caixinha estiver conectada.')),
      cartao(el('h2', {}, 'Pela borda da tela'), chaveBorda(), at('borda', 'mouse', 'Ligar e desligar', 'Vale em qualquer programa'), c.ligada ? [el('span', { class: 'sub' }, 'De que lado do PC a caixinha está?'), el('div', { class: 'linha quebra junta' }, LADOS.map(([q, l]) => pilula(l, c.lado === q, () => poeCtl({ lado: q })))),
        el('span', { class: 'sub' }, 'Esperar na borda antes de passar'), el('div', { class: 'linha quebra junta' }, [[0, 'Nada'], [200, '0,2 s'], [500, '0,5 s']].map(([v, l]) => pilula(l, c.espera === v, () => poeCtl({ espera: v })))),
        ch('full', 'Não passar em jogos', 'Quando houver algo em tela cheia', 'jogos')] : null)),
    el('div', { class: 'larga' }, cartao(el('h2', {}, 'Na caixinha'), el('span', { class: 'sub' }, 'Velocidade do mouse'), el('div', { class: 'linha quebra junta' }, [[0.5, 'Lenta'], [0.8, 'Normal'], [1.2, 'Rápida']].map(([v, l]) => pilula(l, c.velocidade === v, () => poeCtl({ velocidade: v })))),
      ch('vol', 'Avisar com um som', 'Quando passar e quando voltar', 'som'), ch('copia', 'Copiar e colar entre os dois', 'Copie texto em um e cole no outro', 'colar')),
    cartao(el('h2', {}, 'Escrever um texto lá'), el('div', { class: 'linha' }, texto, bt('Escrever', manda))),
    cartao(el('h2', {}, 'Ficou preso?'), el('span', { class: 'sub' }, 'Se a conexão cair, o app fechar ou o PC for bloqueado, tudo volta sozinho.'), bt('Trazer tudo para o PC', () => app.ctlVai('pc').then(() => recado('Tudo no PC')).catch(falha))))));
  app.lanMouse().then((l) => { if (!l || !velho.isConnected) return; velho.hidden = false; velho.replaceChildren(cartao(item('mouse', 'Lan Mouse aberto neste PC', 'Os dois juntos disputam o mouse. Importar traz o lado escolhido e fecha o antigo.', bt('Importar', async () => { try { await app.lanMouseImporta(); recado('Pronto. O app cuida do mouse agora.'); est = await app.estado(); desenha(); } catch (e) { falha(e); } }, null, true)))); }).catch(() => {});
}
