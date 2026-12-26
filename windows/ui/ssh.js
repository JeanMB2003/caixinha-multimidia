// Cartão "Terminal (SSH)" da página Caixinha: vem desligado; ligado, vale só para este PC e apaga sozinho.
let sshD = null, sshRelogio = null; const SSH_HORAS = [[1, 'Depois de 1 hora'], [8, 'Depois de 8 horas'], [0, 'Só quando eu desligar']];
const faltaSsh = (ate) => { if (!ate) return 'Até você desligar'; const m = Math.max(1, Math.round((ate * 1000 - Date.now()) / 60000)); return m < 60 ? `Desliga em ${m} min` : `Desliga em ${Math.round(m / 60)} h`; };
function terminalCx() {
  const c = el('section', { class: 'cartao', id: 'ssh' }); pintaSsh(c); if (cxOk()) app.ssh().then((d) => { sshD = d; pintaSsh(); }).catch(() => {}); return c;
}
const SSH_BLOQ = 'SSH bloqueado na Caixinha';
async function abreSsh() { try { sshD = await app.sshAbre(); if (sshD.bloqueado) recado(SSH_BLOQ); } catch (e) { falha(e); } pintaSsh(); }
async function mudaSsh(d, dizer) { try { sshD = await app.ssh(d); recado(sshD.bloqueado && !d.tira ? SSH_BLOQ : dizer); } catch (e) { recado(erroLimpo(e)); } pintaSsh(); }
function pintaSsh(c = $('ssh')) {
  if (!c) return; clearTimeout(sshRelogio); const eu = sshD && sshD.quem.find((q) => q.eu), horas = Number(localStorage.getItem('sshHoras') ?? 1), velha = !(est.cx.tem || {}).ssh, bloq = !velha && !!sshD && sshD.bloqueado, trava = (b) => { b.disabled = bloq; return b; }, liga = () => mudaSsh({ horas }, 'Terminal ligado para este PC');
  const s = el('select', { 'aria-label': 'Desligar sozinho', onchange: () => { localStorage.setItem('sshHoras', s.value); if (eu) mudaSsh({ horas: Number(s.value) }, 'Prazo trocado'); else pintaSsh(); } }, SSH_HORAS.map(([v, t]) => el('option', { value: v }, t))); s.value = String(horas);
  c.replaceChildren(item('terminal', 'Terminal (SSH)', velha ? 'Atualize a caixinha para usar' : bloq ? SSH_BLOQ : eu ? 'Ligado para este PC' : 'Desligado', velha ? null : trava(seletor(!!eu && !bloq, 'Terminal (SSH)', () => (eu ? mudaSsh({ tira: eu.id }, 'Terminal desligado') : liga())))),
    ...(bloq ? [nota('Para liberar, na Caixinha: Ajustes, Recursos especiais.')] : []),
    ...(velha ? [] : !eu ? bloq ? [trava(bt('Abrir terminal', abreSsh, 'terminal', true))] : [nota('Abre a linha de comando da caixinha neste PC. Entra só com a chave dele, sem senha.')] : [el('div', { class: 'linha quebra junta surge' }, trava(bt('Abrir terminal', abreSsh, 'terminal', true)), trava(bt('Copiar comando', () => { app.copia(sshD.comando); recado('Comando copiado'); }, 'copia')))]),
    ...(velha || bloq ? [] : [item('relog', 'Desligar sozinho', eu ? faltaSsh(eu.ate) : 'Vale a partir de quando você ligar', s)]), ...((sshD && sshD.quem.filter((q) => !q.eu)) || []).map((q) => item('chaves', q.nome, faltaSsh(q.ate), bt('Tirar', () => mudaSsh({ tira: q.id }, q.nome + ' não entra mais')))));
  if (!velha) confereSsh();
}
// a caixinha pode bloquear ou liberar a qualquer hora: com o cartão à vista, confere sozinho. Não repinta debaixo da mão se nada mudou
function confereSsh(ms = 8000) {
  clearTimeout(sshRelogio); sshRelogio = setTimeout(async () => {
    const c = $('ssh'); if (!c) return; const antes = sshD && JSON.stringify([sshD.bloqueado, sshD.quem]);
    if (cxOk() && !document.hidden) try { sshD = await app.ssh(); } catch { /* tenta de novo sozinho */ }
    if (sshD && (JSON.stringify([sshD.bloqueado, sshD.quem]) !== antes || !c.contains(document.activeElement))) pintaSsh(); else confereSsh();
  }, ms);
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && $('ssh') && (est.cx.tem || {}).ssh) confereSsh(0); });
