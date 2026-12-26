const fs = require('node:fs'), path = require('node:path');
const PADRAO = { frigate: '', regras: [], pip: { segundos: 20, segue: true, x: null, y: null, largura: 440, antes: null, tela: 0 }, quieto: { cheia: true, dnd: true }, atraso: true, bandeja: true, camera: '',
  ha: '', haRegras: [], fixados: [], caixinha: null, daCaixinha: {}, semCaixinha: false, casaLink: null, ocultos: {}, segredos: {},
  controle: { ligada: false, lado: 'direita', espera: 0, jogos: true, som: true, colar: true, velocidade: 0.8, teclado: [3, 120], mouse: [3, 121], borda: [3, 122] },
  tema: { qual: 'auto', fundo: 'desfocado', matiz: 222, destaque: null, mix: null, vivo: true, vel: 1 }, papelCx: null, nomes: { curto: true, repetido: true, meus: {} }, links: [], linksCx: null, temSistema: false,
  kronos: { atalho: '', mic: '', saida: '', nome: false, palavra: 'hey_quiron' },
  avisaQueda: true, ext: { auto: true, vista: 0 },
  inicio: null, inicioCasa: null, flutInicio: null, cxBlocos: null, nomesCx: false, nomesFalta: {},
  deck: [[]], flut: { atalho: '', abre: 'resumido', fixo: false, x: null, y: null, sx: null, sy: null, largura: 640, altura: 760, larguraR: 420, alturaR: 740 } };
class Config {
  constructor(pasta) {
    this.arq = path.join(pasta, 'config.json');
    let d = {};
    try { d = JSON.parse(fs.readFileSync(this.arq, 'utf8')); }
    catch (e) { if (e.code !== 'ENOENT') { try { fs.copyFileSync(this.arq, this.arq + '.com-erro'); } catch { /* sem cópia */ } } }
    this.d = { ...PADRAO, ...d, ext: { ...PADRAO.ext, ...(d.ext || {}) }, kronos: { ...PADRAO.kronos, ...(d.kronos || {}) }, quieto: { ...PADRAO.quieto, ...(d.quieto || {}) }, pip: { ...PADRAO.pip, ...(d.pip || {}) }, tema: { ...PADRAO.tema, ...(d.tema || {}) }, nomes: { ...PADRAO.nomes, ...(d.nomes || {}) }, flut: { ...PADRAO.flut, ...(d.flut || {}) }, controle: { ...PADRAO.controle, ...(d.controle || {}) } };
  }
  muda(x) {
    this.d = { ...this.d, ...x, ext: { ...this.d.ext, ...(x.ext || {}) }, kronos: { ...this.d.kronos, ...(x.kronos || {}) }, quieto: { ...this.d.quieto, ...(x.quieto || {}) }, pip: { ...this.d.pip, ...(x.pip || {}) }, tema: { ...this.d.tema, ...(x.tema || {}) }, nomes: { ...this.d.nomes, ...(x.nomes || {}) }, flut: { ...this.d.flut, ...(x.flut || {}) }, controle: { ...this.d.controle, ...(x.controle || {}) } };
    fs.mkdirSync(path.dirname(this.arq), { recursive: true });
    fs.writeFileSync(this.arq + '.novo', JSON.stringify(this.d, null, 2)); // troca de uma vez: queda de luz não deixa pela metade
    fs.renameSync(this.arq + '.novo', this.arq);
    return this.d;
  }
}
module.exports = { Config, PADRAO };
