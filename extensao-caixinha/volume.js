// O volume do YouTube daqui e o volume da caixinha: mexer (ou calar) aqui vale la, e o que mudar la aparece aqui.
// So vale o que a pessoa mexe; ao voltar o som para o PC, volta tambem o volume que ele tinha.
(() => {
  const Y = window.caixinhaYT;
  if (!Y) return;
  let aqui = null, antes = null;      // {v, mudo} do player agora; e como estava antes da caixinha
  let la = null, dele = 0, gesto = 0; // volume da caixinha; ultima vez que a pessoa mudou; ultimo toque dela
  let espera = null, ultimo = 0;

  const vale = (x) => x.mudo ? 0 : x.v;
  const poe = (v, mudo) => document.dispatchEvent(new CustomEvent("caixinha-volume-poe", { detail: v + "," + (mudo ? 1 : 0) }));

  function manda() { // arrastando: no maximo um pedido a cada 120 ms, e sempre o ultimo
    if (espera) return;
    espera = setTimeout(async () => {
      espera = null; ultimo = Date.now();
      const r = await Y.envia({ tipo: "pede", rota: "/controle", dados: { acao: "volume", valor: la } });
      if (!r || !r.ok) Y.toast((r && r.erro) || "Não consegui falar com a caixinha.", true);
    }, Math.max(0, 120 - (Date.now() - ultimo)));
  }
  document.addEventListener("caixinha-volume", (e) => {
    const [v, m] = String(e.detail).split(",").map(Number);
    if (!(v >= 0 && v <= 100)) return;
    aqui = { v, mudo: !!m };
    // o proprio YouTube tambem mexe nisso (video novo, aba que acabou de ser calada)
    if (la === null || !Y.la || Date.now() - gesto > 1500 || Date.now() - Y.S.em < 1500 || vale(aqui) === la) return;
    la = vale(aqui); dele = Date.now();
    manda();
  });
  ["pointerdown", "pointerup", "keydown", "wheel"].forEach((e) => addEventListener(e, () => { gesto = Date.now(); }, { capture: true, passive: true }));
  addEventListener("pointermove", (e) => { if (e.buttons) gesto = Date.now(); }, { capture: true, passive: true });

  // o que a caixinha disse (controle.js pergunta a cada 2 s). Caixinha antiga nao diz o volume, e ai nada muda
  Y.leu = (d) => {
    if (typeof d.volume !== "number" || !Y.la || Date.now() - dele < 2500 || Date.now() - Y.S.em < 1500) return;
    if (!aqui) return document.dispatchEvent(new CustomEvent("caixinha-volume-diz"));
    if (!antes) antes = aqui;
    la = d.volume;
    if (vale(aqui) !== la) poe(la || aqui.v, !la); // no zero fica mudo, para o botao de som trazer de volta o volume de antes
  };
  function devolve() { if (antes) poe(antes.v, antes.mudo); antes = la = null; }
  Y.ouve(() => { if (!Y.ligada) devolve(); });
  addEventListener("pagehide", devolve);
})();
