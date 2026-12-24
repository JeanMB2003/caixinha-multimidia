// Junta o microfone (16 kHz, 16 bits) e percebe quando a pessoa terminou de falar. Sem Electron, dá para testar.
const MS = (b) => b.length / 32, COMECO = 150, SILENCIO = 900, ESPERA = 6000, MAXIMO = 15000;
function forca(b) { let s = 0; const n = b.length >> 1; for (let i = 0; i < n; i++) { const v = b.readInt16LE(i * 2); s += v * v; } return Math.sqrt(s / Math.max(1, n)); }
class Fala {
  // pronto(pcm) uma vez só; null = ninguém falou
  constructor(pronto) { this.pronto = pronto; this.p = []; this.ms = this.som = this.calado = 0; this.fundo = null; this.falou = this.fim = false; }
  poe(b) {
    if (this.fim) return; const f = forca(b), d = MS(b); this.p.push(b); this.ms += d;
    this.fundo = this.fundo === null ? Math.min(f, 400) : f < this.fundo ? f : this.fundo + (f - this.fundo) * (this.falou ? 0 : 0.03); // o barulho da sala
    if (f > Math.max(250, this.fundo * 2.5)) { this.som += d; this.calado = 0; if (this.som >= COMECO) this.falou = true; } else { this.calado += d; if (!this.falou && this.calado > 300) this.som = 0; }
    if (this.falou ? this.calado >= SILENCIO || this.ms >= MAXIMO : this.ms >= ESPERA) this.acaba();
  }
  acaba() { if (this.fim) return; this.fim = true; this.pronto(this.falou ? Buffer.concat(this.p) : null); }
}
module.exports = { Fala };
