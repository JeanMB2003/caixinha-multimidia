// Cadastro e arrumação dos aparelhos pela caixinha (/pc/aparelhos). Ela fala com a Tuya e guarda as chaves; aqui só passam pedidos e telas.
const { EventEmitter } = require('node:events');
const DURA = 100000, FAZ = new Set(['comeca', 'cancela', 'guarda', 'escolhe', 'prova', 'troca', 'desfaz', 'configura', 'tira', 'esquece', 'testa', 'olha', 'posicao']); // adicionar à mão fica só na caixinha: nenhuma chave sai deste PC
class Aparelhos extends EventEmitter {
  constructor(cx) { super(); this.cx = cx; this.d = null; this.ate = 0; this.vez = 0; }
  poe(d) { this.d = d; this.emit('mudou', d); }
  // alguém está com a Casa aberta: segue por mais um tempo. Devolve o que já se sabe, ou espera um pouco pela primeira resposta
  async olha() {
    if (this.cx.estado !== 'conectada') { if (this.d) this.larga(); return null; }
    this.ate = Date.now() + DURA; if (!this.indo && !(this.d && this.d.tem === false && Date.now() - this.semEm < 60000)) this.laco();
    for (let i = 0; !this.d && i < 25; i++) await new Promise((ok) => { setTimeout(ok, 100); });
    return this.d;
  }
  larga() { this.vez++; this.indo = false; this.ate = 0; this.poe(null); }
  async laco() {
    this.indo = true; const vez = ++this.vez; let v = '', falhas = 0;
    while (vez === this.vez && Date.now() < this.ate) {
      try {
        const r = await this.cx.pede('GET', `/pc/aparelhos?v=${v}&espera=25`, { ms: 33000 }); if (vez !== this.vez) return;
        falhas = 0; v = r.v; this.poe({ ...r, tem: true });
      } catch (e) {
        if (vez !== this.vez) return; if (e.codigo === 404) { this.semEm = Date.now(); this.poe({ tem: false }); break; } // caixinha antiga
        v = ''; if (++falhas === 2 && this.d) this.poe({ ...this.d, ok: false, erro: e.message }); await new Promise((ok) => { setTimeout(ok, Math.min(15000, 1000 * falhas)); });
      }
    }
    if (vez === this.vez) this.indo = false;
  }
  // a recusa também é resposta: a tela precisa saber se está ocupado, se faltou confirmar ou se o cadastro acabou
  async faz(d) {
    if (!d || !FAZ.has(d.faz)) throw new Error('Isso só dá para fazer na tela da caixinha');
    try { return { ...(await this.cx.pede('POST', '/pc/aparelhos', { dados: d, ms: 40000 })), ok: true }; }
    catch (e) { const x = e.dados || {}; return { ok: false, erro: e.message, ocupado: x.ocupado || '', confirma: !!x.confirma, acabou: !!x.acabou }; }
  }
}
module.exports = { Aparelhos };
