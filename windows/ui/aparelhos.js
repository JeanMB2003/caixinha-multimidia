// O que a caixinha sabe de cada aparelho (cadastro, teclas, avisos), para a janela e para o flutuante. Só existe com a casa vindo dela
const Apar = { d: null };
const temApar = () => !!est && est.ha.via === 'caixinha' && !est.ha.so && !!Apar.d && Apar.d.tem === true, aparOk = () => temApar() && !!Apar.d.ok && est.cx.estado === 'conectada';
const TIPOSAP = { int: ['Interruptor', 'tecla', '#3b86dc', 'É um interruptor'], lam: ['Lâmpada', 'bulb', '#c98a0c', 'É uma lâmpada'], tom: ['Tomada', 'plug', '#149a72', 'É uma tomada'], cor: ['Cortina', 'cortina', '#6a5ae0', 'É uma cortina'], cam: ['Câmera', 'cam', '#534AB7', 'É uma câmera'], out: ['Outro', 'medidor', '#5F6B8A', 'É outro tipo de aparelho'] };
const tipoAp = (t) => TIPOSAP[t] || TIPOSAP.out;
const COMODOSAP = ['Sala', 'Cozinha', 'Quarto', 'Banheiro', 'Garagem', 'Quintal', 'Lavanderia'];
const comodosAp = () => [...new Set([...((Apar.d && Apar.d.comodos) || []), ...COMODOSAP])].sort((a, b) => a.localeCompare(b));
const aparRef = (ref) => ((Apar.d && Apar.d.aparelhos) || []).find((a) => a.ref === ref);
const teclasAp = (a) => a.teclas || [], variasAp = (a) => ['int', 'tom', 'out'].includes(a.tipo) && teclasAp(a).length > 1; // cada tecla com o seu nome, ou um nome só para tudo
const semNomeAp = (a) => teclasAp(a).filter((t) => t.sem_nome && t.uso !== 'nao');
const idsAp = (a) => (a.tipo === 'cam' ? ['camera.' + a.ref] : a.tipo === 'cor' ? ['cover.' + a.ref] : [...teclasAp(a).map((t) => t.id).filter(Boolean), 'sensor.' + a.ref]).filter((id) => Casa.itens.has(id));
const nomeAp = (a) => (variasAp(a) ? a.nome : (teclasAp(a)[0] || {}).nome || a.nome) || 'Aparelho';
// de um quadro da Casa ao aparelho dele: { a, t }, com a tecla se ele for uma
function aparDe(id) { const [d, ref] = id.split('.'); for (const a of (Apar.d && Apar.d.aparelhos) || []) { if (['camera', 'cover', 'sensor'].includes(d) && a.ref === ref) return { a, t: null }; const t = teclasAp(a).find((x) => x.id === id); if (t) return { a, t }; } return null; }

const aparPeca = (e, f) => { e.dataset.apar = ''; e.apar = f; f(); return e; };
function recebeApar(d) { Apar.d = d || null; for (const e of document.querySelectorAll('[data-apar]')) if (e.apar) e.apar(); if (typeof Jan !== 'undefined') Jan.novidade(); }
const leApar = () => app.aparelhos().then(recebeApar).catch(() => {});
// enquanto a Casa está na tela o PC continua perguntando; no cadastro, mesmo com a janela atrás de outra: sem notícia, a caixinha cancela
setInterval(() => { const jan = typeof Jan !== 'undefined' && Jan.d; if (jan || (!document.hidden && document.querySelector('[data-apar]'))) leApar(); }, 15000);
async function pedeApar(d, calado) { const r = await app.aparelhosFaz(d).catch((e) => ({ ok: false, erro: erroLimpo(e) })); if (!r.ok && !r.ocupado && !r.acabou && !(calado && r.confirma)) recado(r.erro || 'A caixinha não aceitou.'); return r; }

// testar algo que pode abrir um portão: a caixinha recusa na primeira vez, e o segundo toque confirma
const certosAp = {};
async function testaCerto(d) { const k = [d.faz, d.ref || '', d.dp].join(), sim = certosAp[k] > Date.now(); delete certosAp[k]; const r = await pedeApar(sim ? { ...d, certeza: true } : d, true); if (r.confirma) { certosAp[k] = Date.now() + 4000; recado('Isso pode abrir um portão. Toque de novo para confirmar.'); } return r; }

// o que pede atenção, do mais urgente ao menos: [ícone, título, texto, página da janela, dados dela]
function avisosAp() {
  const l = (Apar.d && Apar.d.aparelhos) || [], fora = l.filter((a) => a.fora);
  return [...fora.filter((a) => a.sugere).map((a) => ['acha', nomeAp(a) + ' sumiu e apareceu um parecido', 'É do mesmo modelo. Quer colocar no lugar?', 'codigo', { lugar: a.ref }]),
    ...fora.filter((a) => !a.sugere).map((a) => ['semfio', nomeAp(a) + ' não está respondendo', 'Toque para ver o que fazer', 'ap', { ref: a.ref, id: idsAp(a)[0] }]),
    ...l.filter((a) => a.tipo !== 'cam' && !a.fora && (!a.pronto || semNomeAp(a).length)).map((a) => { const n = semNomeAp(a).length, t = teclasAp(a).length; return ['edita', 'Falta dar nome: ' + a.nome, variasAp(a) && n ? `${n} de ${t} teclas ainda sem nome` : 'Toque para dar nome', 'nomear', { fila: [a.ref], ix: 0, solto: true }]; }),
    ...l.filter((a) => (a.esperando || []).length).map((a) => ['bulb', (a.esperando.length === 1 ? a.esperando[0].nome + ' ficou sem tecla' : a.esperando.length + ' luzes ficaram sem tecla'), 'Depois da troca do aparelho', 'ajustes', { ref: a.ref }])];
}
// uma linha no começo de Tudo: um aviso aparece inteiro; vários viram um resumo. abre(página, dados)
function faixaAp(abre) {
  const f = el('div', { class: 'faixaap' });
  return aparPeca(f, () => {
    if (!temApar()) return f.replaceChildren(); const linha = (ic, a, b, vai1) => el(vai1 ? 'button' : 'div', { ...(vai1 ? { type: 'button', onclick: vai1 } : { role: 'status' }), class: 'avisoap' + (vai1 ? '' : ' erro1') }, icone(ic, 22), dois(a, b), vai1 ? icone('chev', 18) : null);
    if (!Apar.d.ok) return f.replaceChildren(linha('semcontato', 'A caixinha perdeu contato com os aparelhos', 'Os interruptores da parede continuam funcionando. Ela tenta de novo sozinha.'));
    const l = avisosAp(); if (!l.length) return f.replaceChildren(); const [ic, a, b, p, x] = l[0];
    f.replaceChildren(l.length === 1 ? linha(ic, a, b, () => abre(p, x)) : linha('alerta', l.length + ' avisos da casa', l.map((y) => y[1].replace(' não está respondendo', ' fora do ar').replace(' e apareceu um parecido', '').replace(/^Falta dar nome: (.*)$/, '$1 sem nome')).join(' · '), () => abre('avisos', {})));
  });
}
// sem contato, espera a caixinha voltar; numa caixinha que ainda não sabe cadastrar, diz isso em vez de sumir
const semRota = () => !!est && est.ha.via === 'caixinha' && !est.ha.so && !!Apar.d && Apar.d.tem === false;
function adicionar(f, so) { const vai1 = () => (semRota() ? recado('Esta caixinha ainda não sabe adicionar pelo PC. Atualize a caixinha, ou adicione pela tela dela.') : f()), b = so ? botao('plus', 'Adicionar aparelho', vai1) : bt('Adicionar', vai1, 'plus', true); return aparPeca(b, () => { b.hidden = !temApar() && !semRota(); b.disabled = !semRota() && !aparOk(); }); }
