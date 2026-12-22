// Janela escondida que só existe com "Chamar pelo nome" ligado: entrega o microfone ao programa em blocos de 64 ms
(async () => {
  const e = await app.estado(), id = e.config.kronos.mic, pede = (d) => navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true, ...(d ? { deviceId: { exact: d } } : {}) } });
  let f; try { f = await pede(id); } catch { try { f = await pede(''); } catch { return app.nomeAudio(null); } }
  f.getAudioTracks()[0].onended = () => app.nomeAudio(null); // tiraram o microfone
  const ctx = new AudioContext({ sampleRate: 16000 }), no = ctx.createScriptProcessor(1024, 1, 1); ctx.createMediaStreamSource(f).connect(no); no.connect(ctx.destination);
  no.onaudioprocess = (x) => { const c = x.inputBuffer.getChannelData(0), b = new Int16Array(c.length); for (let i = 0; i < c.length; i++) b[i] = Math.max(-1, Math.min(1, c[i])) * 32767; app.nomeAudio(b.buffer); };
})();
