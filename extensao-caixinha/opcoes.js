const $ = (id) => document.getElementById(id);

chrome.storage.sync.get(["ip", "chave", "mini"]).then(async (s) => {
  let c = s;
  if (!s.chave) try { c = Object.assign({}, s, await (await fetch(chrome.runtime.getURL("config.json"))).json()); } catch (e) { /* sem o app */ }
  $("ip").value = c.ip || "";
  $("chave").value = c.chave || "";
  $("mini").setAttribute("aria-checked", String(c.mini !== false));
});

$("mini").onclick = () => { const v = $("mini").getAttribute("aria-checked") !== "true"; $("mini").setAttribute("aria-checked", String(v)); chrome.storage.sync.set({ mini: v }); };

$("salvar").addEventListener("click", async () => {
  const ip = $("ip").value.trim() || "";
  const chave = $("chave").value.trim();
  await chrome.storage.sync.set({ ip, chave });
  const st = $("st");
  st.className = "";
  st.textContent = "Testando…";
  try {
    const r = await fetch(`http://${ip}:8097/status`);
    const d = await r.json();
    if (!d.ok) throw new Error();
    // confere a chave com um pedido que nao toca nada
    const r2 = await fetch(`http://${ip}:8097/controle`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chave, acao: "nada" }),
    });
    if (r2.status === 403) throw new Error("chave");
    st.className = "ok";
    st.textContent = "Salvo. A caixinha respondeu e a chave está certa.";
  } catch (e) {
    st.className = "erro";
    st.textContent = e.message === "chave" ? "A caixinha respondeu, mas a chave está errada."
      : "Não consegui falar com a caixinha nesse endereço.";
  }
});
