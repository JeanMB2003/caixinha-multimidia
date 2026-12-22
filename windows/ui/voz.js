// Barra do assistente neste PC (a mesma animação da caixinha). O microfone só abre quando a pessoa chama.
const TIT = { ouvindo: 'Ouvindo', pensando: 'Só um instante', falando: 'Quíron', erro: 'Não entendi' };
let fase = 'parado', mic = null, som = null, some = 0, pos = [0, 0.3], antes = performance.now(), nivel = 0;
const tit = el('span', { class: 'ktit' }), fala = el('div', { class: 'kfala' }), luz = el('div'), faixa = el('div', { class: 'kfaixa', 'aria-hidden': 'true' }, luz);
document.body.append(el('div', { class: 'kcaixa' }, botao('x', 'Parar', () => fecha(), 'kx'), el('div', { class: 'ktexto', 'aria-live': 'polite' }, tit, fala), faixa));
function soltaMic() { if (!mic) return; mic.faixa.getTracks().forEach((t) => t.stop()); mic.no.disconnect(); mic.ctx.close(); mic = null; }
function fecha() { clearTimeout(some); soltaMic(); if (som) { som.pause(); som = null; } fase = 'parado'; app.vozFecha(); }
async function abreMic(id) {
  soltaMic(); const f = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true, ...(id ? { deviceId: { exact: id } } : {}) } });
  if (fase !== 'ouvindo') return f.getTracks().forEach((t) => t.stop());
  const ctx = new AudioContext({ sampleRate: 16000 }), no = ctx.createScriptProcessor(1024, 1, 1); ctx.createMediaStreamSource(f).connect(no); no.connect(ctx.destination); mic = { faixa: f, ctx, no };
  no.onaudioprocess = (e) => { const x = e.inputBuffer.getChannelData(0), b = new Int16Array(x.length); let p = 0; for (let i = 0; i < x.length; i++) { const v = Math.max(-1, Math.min(1, x[i])); b[i] = v * 32767; p = Math.max(p, Math.abs(v)); } nivel = Math.max(p, nivel * 0.8); if (fase === 'ouvindo') app.vozAudio(b.buffer); };
}
app.ouve(async (n) => {
  if (n.tipo !== 'voz') return; fase = n.fase; clearTimeout(some); tit.textContent = TIT[fase]; faixa.classList.toggle('erro', fase === 'erro');
  if (fase !== 'ouvindo') soltaMic(); if (fase === 'ouvindo') { fala.replaceChildren(' '); if (som) { som.pause(); som = null; } saida = n.saida; try { await abreMic(n.mic); } catch { fase = 'erro'; tit.textContent = 'Sem microfone'; fala.textContent = 'O Windows não liberou o microfone escolhido.'; faixa.classList.add('erro'); some = setTimeout(fecha, 5000); } }
  else if (fase === 'falando') {
    const p = (n.texto || '').split(' ').map((x) => el('span', {}, x + ' ')); fala.replaceChildren(...p); som = new Audio(n.url); const s = som; if (saida) await s.setSinkId(saida).catch(() => {});
    s.ontimeupdate = () => { const i = Math.floor((s.currentTime / (s.duration || 1)) * p.length); p.forEach((x, k) => { x.className = k < i ? 'foi' : k === i ? 'agora' : ''; }); }; // acompanha a voz palavra por palavra
    s.onended = () => { some = setTimeout(fecha, 1500); }; s.onerror = () => { some = setTimeout(fecha, 6000); }; s.play().catch(() => { some = setTimeout(fecha, 6000); });
  } else { if (n.texto || fase === 'erro') fala.textContent = n.texto || ''; if (fase === 'erro') some = setTimeout(fecha, 5000); }
});
let saida = '';
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') fecha(); });
const calmo = matchMedia('(prefers-reduced-motion: reduce)');
(function quadro(ms) {
  const t = ms / 1000, dt = Math.min(0.05, (ms - antes) / 1000); antes = ms; let c = 0, l = 0;
  if (fase === 'ouvindo') l = 0.22 + (calmo.matches ? 0.1 : 0.06 * Math.sin(t * 2.9) + Math.min(0.55, nivel * 1.6)); else if (fase === 'pensando') { c = calmo.matches ? 0 : 0.36 * Math.sin(t * 3.6); l = 0.22; } else if (fase === 'falando') l = 0.58 + (calmo.matches ? 0 : 0.2 * Math.sin(t * 6.3) * (0.7 + 0.3 * Math.sin(t * 2.1)));
  const k = 1 - Math.exp(-dt * 12); pos[0] += (c - pos[0]) * k; pos[1] += (l - pos[1]) * k; luz.style.left = (50 + (pos[0] - pos[1] / 2) * 100) + '%'; luz.style.width = Math.max(0, pos[1] * 100) + '%'; requestAnimationFrame(quadro);
})(performance.now());
