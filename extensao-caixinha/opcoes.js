const $ = (id) => document.getElementById(id);

chrome.storage.sync.get(["ip", "chave", "pausarAqui"]).then((c) => {
  $("ip").value = c.ip || "192.168.3.104";
  $("chave").value = c.chave || "";
  $("pausar").checked = c.pausarAqui !== false;
});

$("salvar").addEventListener("click", async () => {
  const ip = $("ip").value.trim() || "192.168.3.104";
  const chave = $("chave").value.trim();
  await chrome.storage.sync.set({ ip, chave, pausarAqui: $("pausar").checked });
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
