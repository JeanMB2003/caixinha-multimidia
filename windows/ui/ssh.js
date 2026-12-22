// Cartão "Terminal (SSH)" da página Caixinha: vem desligado; ligado, vale só para este PC e apaga sozinho.
let sshD = null, sshRelogio = null; const SSH_HORAS = [[1, 'Depois de 1 hora'], [8, 'Depois de 8 horas'], [0, 'Só quando eu desligar']];
const faltaSsh = (ate) => { if (!ate) return 'Até você desligar'; const m = Math.max(1, Math.round((ate * 1000 - Date.now()) / 60000)); return m < 60 ? `Desliga em ${m} min` : `Desliga em ${Math.round(m / 60)} h`; };
function terminalCx() {
  const c = el('section', { class: 'cartao', id: 'ssh' }); pintaSsh(c); if (cxOk()) app.ssh().then((d) => { sshD = d; pintaSsh(); }).catch(() => {}); return c;
}
async function mudaSsh(d, dizer) { try { sshD = await app.ssh(d); recado(dizer); } catch (e) { recado(erroLimpo(e)); } pintaSsh(); }
function pintaSsh(c = $('ssh')) {
  if (!c) return; clearTimeout(sshRelogio); const eu = sshD && sshD.quem.find((q) => q.eu), horas = Number(localStorage.getItem('sshHoras') ?? 1), velha = !(est.cx.tem || {}).ssh, liga = () => mudaSsh({ horas }, 'Terminal ligado para este PC');
  const s = el('select', { 'aria-label': 'Desligar sozinho', onchange: () => { localStorage.setItem('sshHoras', s.value); if (eu) mudaSsh({ horas: Number(s.value) }, 'Prazo trocado'); else pintaSsh(); } }, SSH_HORAS.map(([v, t]) => el('option', { value: v }, t))); s.value = String(horas);
  c.replaceChildren(item('terminal', 'Terminal (SSH)', velha ? 'Atualize a caixinha para usar' : eu ? 'Ligado para este PC' : 'Desligado', velha ? null : seletor(!!eu, 'Terminal (SSH)', () => (eu ? mudaSsh({ tira: eu.id }, 'Terminal desligado') : liga()))),
    ...(velha ? [] : !eu ? [nota('Abre a linha de comando da caixinha neste PC. Entra só com a chave dele, sem senha.')] : [el('div', { class: 'linha quebra junta surge' }, bt('Abrir terminal', () => app.sshAbre().catch(falha), 'terminal', true), bt('Copiar comando', () => { app.copia(sshD.comando); recado('Comando copiado'); }, 'copia'))]),
    ...(velha ? [] : [item('relog', 'Desligar sozinho', eu ? faltaSsh(eu.ate) : 'Vale a partir de quando você ligar', s)]), ...((sshD && sshD.quem.filter((q) => !q.eu)) || []).map((q) => item('chaves', q.nome, faltaSsh(q.ate), bt('Tirar', () => mudaSsh({ tira: q.id }, q.nome + ' não entra mais')))));
  if (eu) sshRelogio = setTimeout(() => { if (!$('ssh')) return; app.ssh().then((d) => { sshD = d; pintaSsh(); }).catch(() => {}); }, 30000);
}
