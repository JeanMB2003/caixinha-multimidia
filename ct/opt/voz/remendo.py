#!/usr/bin/env python3
"""Aplica no linux-voice-assistant 2.2.1: cancelamento de eco e chamar o nome interrompe a fala."""
import shutil
from pathlib import Path
R = Path("/opt/voz/lva/linux_voice_assistant")
shutil.copy("/opt/voz/eco.py", R / "eco.py")
shutil.copy("/opt/voz/confirma.py", R / "confirma.py")
shutil.copy("/opt/voz/encerra.py", R / "encerra.py")


def troca(arq, pares):
    p, o = R / arq, (R / arq).with_suffix(".py.original")
    if not o.exists():
        shutil.copy(p, o)
    s = o.read_text()
    for a, b in pares:
        assert s.count(a) == 1, (arq, s.count(a), a[:60])
        s = s.replace(a, b)
    p.write_text(s)


troca("__main__.py", [
    ("            while True:\n                # Shape: (block_size, n_channels)",
     "            from .eco import CORTE_FALANDO, Eco, notas_da_fala\n            eco = Eco(block_size)\n            from .confirma import Confirma\n            confirma = Confirma()\n            while True:\n                # Shape: (block_size, n_channels)"),
    ("                # Save raw before any processing\n",
     "                # caixinha: ganho para o HA e copia sem eco para a palavra de ativacao\n"
     "                channel_chunks[0], audio_sem_eco = eco((raw[:, 0] if n_channels > 1 else raw.reshape(-1)) * mic_vol_scalar)\n"
     "                audio_chunk = channel_chunks[0]\n                # Save raw before any processing\n"),
    ("micro_features.process_streaming(audio_chunk)", "micro_features.process_streaming(audio_sem_eco)"),
    ("oww_features.process_streaming(audio_chunk)", "oww_features.process_streaming(audio_sem_eco)"),
    ("wake_word_running = gate_wake_words(wake_words, oww_features, satellite is None or satellite.pipeline.active, wake_word_running)",
     "# caixinha: durante a fala a palavra de ativacao continua valendo e interrompe\n"
     "                    confirma.ouve(audio_sem_eco, audio_chunk, audio_chunk_unprocessed)\n"
     "                    falando = satellite is not None and satellite.pipeline.falando\n"
     "                    wake_word_running = gate_wake_words(wake_words, oww_features, satellite is None or (satellite.pipeline.active and not falando and not confirma.adiantado), wake_word_running)"),
    ("                    if satellite is not None:\n                        satellite.pipeline.handle_audio(audio_chunk, audio_chunk_2)",
     "                    if satellite is not None and not confirma.adiantado:     # caixinha: antes da segunda checagem o som fica retido no confirma\n                        satellite.pipeline.handle_audio(audio_chunk, audio_chunk_2)"),
    ("                        now = time.monotonic()\n                        detections, last_active = process_wake_words(state, wake_words, micro_inputs, oww_inputs, last_active, now)",
     "                        now = time.monotonic()\n"
     "                        # caixinha: por cima da propria fala a nota sai menor (a fala sozinha nao passa de 0,11)\n"
     "                        cheio = state.wake_word_1_threshold\n"
     "                        if falando:\n                            state.wake_word_1_threshold = min(cheio, CORTE_FALANDO)\n"
     "                        try:\n"
     "                            with notas_da_fala(wake_words, falando, eco):\n"
     "                                detections, last_active = process_wake_words(state, wake_words, micro_inputs, oww_inputs, last_active, now)\n"
     "                        finally:\n                            state.wake_word_1_threshold = cheio"),
    ("                            satellite.pipeline.wakeup(wake_word, detection)",
     "                            confirma.pede(wake_word, detection, falando)     # caixinha: so acorda (ou se interrompe) depois da segunda checagem\n"
     "                        confirma.resolve(satellite.pipeline)"),
])
troca("pipeline/standard.py", [
    ("                    self._emit(LVAEvent.STT_TEXT, {\"text\": stt_text})\n",
     "                    self._emit(LVAEvent.STT_TEXT, {\"text\": stt_text})\n"
     "                    # caixinha: \"parar\", \"stop\", \"tchau\" encerram a conversa, sem resposta\n"
     "                    from ..encerra import encerra\n"
     "                    if encerra(stt_text):\n"
     "                        _LOGGER.info(\"Conversa encerrada por voz\")\n"
     "                        self._continue_conversation = False\n"
     "                        self.stop_listening()\n                        return\n"),
    ("    @property\n    def announcing(self) -> bool:",
     '''    @property
    def falando(self) -> bool:
        """caixinha: a resposta (ou um aviso) esta tocando."""
        return self.state.stop_word_requests.active and (self._pipeline_active or self._announce_ducking)

    def interrompe(self) -> None:
        """caixinha: chamaram de novo durante a fala. Cala, sem a pergunta de continuacao, e encerra a rodada no HA."""
        _LOGGER.info("Fala interrompida pela palavra de ativacao")
        self._continue_conversation = False
        if self._run_requested:
            self._abort_run()
        self.stop_listening()

    def desiste(self) -> None:
        """caixinha: o sinal foi dado, mas a segunda checagem negou. Apaga tudo sem som nenhum."""
        if not self._pipeline_active or self._tts_played:
            return
        _LOGGER.info("Ativacao cancelada pela segunda checagem")
        self._continue_conversation = False
        self._pipeline_active = False
        self._listening_pending = False
        self.state.stop_word_requests.release(_STOP_WORD_OWNER)
        if self._run_requested:
            self._abort_run()
        self.state.tts_player.stop()
        self.unduck()
        self._emit(LVAEvent.IDLE)

    @property
    def announcing(self) -> bool:'''),
])
troca("player/libmpv.py", [
    ("        self._mpv.pause = stop_first\n", "        self._url, self._avisou = url, 0.0\n        self._mpv.pause = stop_first\n"),
    ("                self._position_reported_at = time.monotonic()\n",
     "                self._position_reported_at = time.monotonic()\n"
     "            # caixinha: posicao da fala para o texto da telinha acompanhar\n"
     "            if \"[tts]\" in self._log.name and self._position_reported_at - getattr(self, \"_avisou\", 0.0) > 0.2:\n"
     "                self._avisou = self._position_reported_at\n"
     "                try:\n"
     "                    with open(\"/run/voz/posicao.tmp\", \"w\") as f:\n"
     "                        json.dump({\"url\": getattr(self, \"_url\", \"\"), \"pos\": value, \"em\": self._position_reported_at}, f)\n"
     "                    os.replace(\"/run/voz/posicao.tmp\", \"/run/voz/posicao.json\")\n"
     "                except OSError:\n                    pass\n"),
    ("import logging\nimport threading\n", "import json\nimport logging\nimport os\nimport threading\n"),
])
troca("wake_word/detection.py", [
    ("            _LOGGER.debug(\"Wake word '%s' accepted (slot %d, probability %.3f, threshold %.3f)\"",
     "            _LOGGER.info(\"Wake word '%s' accepted (slot %d, probability %.3f, threshold %.3f)\""),
])
print("ok")
