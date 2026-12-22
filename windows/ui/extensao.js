// Extensão do navegador: o app deixa a pasta pronta (com endereço e chave), atualiza sozinho e mostra o que cada navegador tem
let extD = null, extPassos = '', telaExt = -1;
async function leExt() { try { extD = await app.extensao(); } catch (e) { extD = { erro: erroLimpo(e), vistos: [] }; } if (tela === 'extensao') desenha(); }
const diaHora = (t) => { const d = new Date(t); return (ehHoje(d) ? 'hoje' : d.toLocaleDateString('pt-BR')) + ', ' + hora(d); };
function extensao(m) {
  if (telaExt !== desenha.vez) { telaExt = desenha.vez; leExt(); }
  const d = extD || { vistos: [] }, auto = est.config.ext.auto;
  const abre = async (chave, dizer) => { if (d.pasta) app.copia(d.pasta); try { await app.extAbre(chave); recado(dizer || 'Página aberta. O caminho da pasta já está copiado.'); } catch (e) { falha(e); } };
  const nav = (l, cor, a, chave, nome) => {
    const v = d.vistos.find((x) => x.nav === nome), b = el('span', { class: 'bola' }, l), marca = bola('check', 'cinza'); b.style.background = cor; b.style.color = '#fff'; marca.classList.add('certo');
    const cabeca = el('div', { class: 'linha' }, b, el('div', { class: 'cresce' }, el('strong', {}, a), el('div', { class: 'sub' + (v ? ' certo' : '') }, v ? 'Instalada · versão ' + v.versao : 'Não instalada')));
    if (!v) return cartao(cabeca, item('baixa', 'Pronta para instalar', d.versao ? 'Já está neste PC, versão ' + d.versao : 'Preparando a pasta…'), bt('Instalar no ' + nome, () => { extPassos = chave; desenha(); }, 'plus', true));
    return cartao(cabeca, el('div', { class: 'linha' }, marca, dois(auto ? 'Atualizada sozinha' : 'Atualização parada', d.versao && v.versao !== d.versao ? `A ${d.versao} entra em até 30 min` : 'Última conversa: ' + diaHora(v.t * 1000)), seletor(auto, 'Atualizar sozinha', () => mudaEDesenha({ ext: { auto: !auto } }))),
      el('div', { class: 'meia' }, bt('Reinstalar', () => { extPassos = chave; desenha(); }, 'restart'), bt('Remover', () => abre(chave, 'Na página que abriu, clique em Remover em "Tocar na Caixinha".'))));
  };
  const passo = (n, a, b, ...r) => el('div', { class: 'linha' }, el('span', { class: 'bola' }, String(n)), dois(a, b), r), nomeP = { edge: 'Edge', chrome: 'Chrome' }[extPassos];
  m.append(titulo('Extensão do navegador', 'Tocar na Caixinha: manda vídeos, músicas e páginas para ela'), d.erro ? cartao(nota(d.erro)) : '', duas(nav('E', '#0f6cbd', 'Microsoft Edge', 'edge', 'Edge'), nav('C', '#1c7a35', 'Google Chrome', 'chrome', 'Chrome')),
    nomeP ? cartao(cab('Instalando no ' + nomeP, botao('x', 'Fechar os passos', () => { extPassos = ''; desenha(); }, 'redondo mini')), passo(1, 'Baixar do GitHub', 'Feito pelo app', el('span', { class: 'certo' }, icone('check'))), passo(2, 'Ligar o modo do desenvolvedor', 'A chave fica no canto da página de extensões', bt('Abrir a página', () => abre(extPassos), 'win')), passo(3, 'Carregar sem compactação', 'O caminho já vai copiado: é só colar', bt('Copiar caminho', () => { if (d.pasta) { app.copia(d.pasta); recado('Caminho copiado'); } })), passo(4, 'Conectar com a caixinha', d.chave ? 'Endereço e chave preenchidos pelo app' : 'Conecte a caixinha para preencher a chave', d.chave ? nota('Automático') : null), nota('Se houver uma versão antiga, remova ela primeiro. Os passos 2 e 3 são exigência do navegador e só acontecem uma vez.')) : '',
    cartao(el('h2', {}, 'Atualizações'), item('restart', 'Procurar versão nova no GitHub', auto ? 'Uma vez por dia e ao abrir o app' + (est.config.ext.vista ? '. Última: ' + diaHora(est.config.ext.vista) : '') : 'Só quando você pedir', bt('Procurar agora', async (e) => { const b = e.currentTarget; b.disabled = true; try { const r = await app.extProcura(); recado(r.mudou ? 'Atualizada para a ' + r.versao : 'Já é a mais nova: ' + r.versao); leExt(); } catch (x) { falha(x); } b.disabled = false; }))),
    cartao(el('h2', {}, 'Como usar'), item('yt', 'Em um vídeo do YouTube', 'Tocar na caixinha ou pôr na fila, embaixo do título'), item('nota', 'No ícone da extensão', 'O que toca, tempo, volume, busca e trazer para este PC'), item('link', 'Botão direito em um link ou página', 'Abrir na caixinha. Também com Alt+Shift+L')));
}
