#!/usr/bin/env python3
"""Hub da voz: um endereco so (porta 10700) para tudo que fala Wyoming neste servidor.

Quem liga aqui (Home Assistant, caixinha) recebe uma lista unica: ouvir, falar e palavra de ativacao. Cada pedido vai
para o servico certo, sem mexer nos dados:
  transcribe  -> filtro de voz, que chama o Whisper (nome "direto" vai ao Whisper sem o filtro)
  synthesize  -> Piper
  detect      -> palavra de ativacao
Servico fora do ar some da lista; os outros continuam. So biblioteca padrao.
"""
import asyncio, json, logging, os, sys, time

E = os.environ.get
PORTA = int(E("HUB_PORTA", "10700"))
DESTINOS = {"asr": E("HUB_ASR", "127.0.0.1:10350"), "direto": E("HUB_DIRETO", "127.0.0.1:10300"),
            "tts": E("HUB_TTS", "127.0.0.1:10200"), "wake": E("HUB_WAKE", "127.0.0.1:10400")}
NOME = E("HUB_NOME", "IA Local")
LISTA = 20           # segundos que a lista de servicos vale
log = logging.getLogger("hub")


async def le(r):
    """Um pedido inteiro: (tipo, dados, bytes como vieram). None quando a ligacao fecha."""
    l = await r.readline()
    if not l.strip():
        return None
    d = json.loads(l)
    mais = await r.readexactly(d.get("data_length") or 0)
    carga = await r.readexactly(d.get("payload_length") or 0)
    dados = dict(d.get("data") or {})
    if mais:
        dados.update(json.loads(mais))
    return d["type"], dados, l + mais + carga


def monta(tipo, dados=None):
    b = json.dumps(dados or {}, ensure_ascii=False).encode()
    return json.dumps({"type": tipo, "version": "1.5.2", "data_length": len(b)}).encode() + b"\n" + b


async def liga(papel):
    h, p = DESTINOS[papel].rsplit(":", 1)
    return await asyncio.wait_for(asyncio.open_connection(h, int(p), limit=1 << 20), 3)


async def pergunta(papel):
    try:
        r, w = await liga(papel)
        try:
            w.write(monta("describe"))
            await w.drain()
            while True:
                e = await asyncio.wait_for(le(r), 4)
                if e is None:
                    return None
                if e[0] == "info":
                    return e[1]
        finally:
            w.close()
    except (OSError, asyncio.TimeoutError, ValueError, asyncio.IncompleteReadError) as x:
        log.warning("%s nao respondeu: %s", papel, x or type(x).__name__)
        return None


class Hub:
    lista, em, trava = None, 0.0, None

    async def info(self):
        self.trava = self.trava or asyncio.Lock()
        async with self.trava:
            if self.lista and time.monotonic() - self.em < LISTA:
                return self.lista
            papeis = ["asr", "tts", "wake"]
            r = dict(zip(papeis, await asyncio.gather(*map(pergunta, papeis))))
            d = {k: [] for k in ("asr", "tts", "handle", "intent", "wake", "mic", "snd")}
            for p in papeis:
                for s in (r[p] or {}).get(p, []):
                    d[p].append({**s, "name": NOME if not d[p] else s["name"]})
            self.lista, self.em = d, time.monotonic() if all(r.values()) else 0
            return d

    async def atende(self, r, w):
        ligados, atual, tarefas = {}, None, []

        async def volta(papel, ur):
            try:
                while b := await ur.read(65536):
                    w.write(b)
                    await w.drain()
            except (OSError, ConnectionError):
                pass
            if ligados.pop(papel, None):      # o servico terminou: quem pediu precisa saber
                w.close()

        async def para(papel):
            if papel not in ligados:
                ur, uw = await liga(papel)
                ligados[papel] = uw
                tarefas.append(asyncio.create_task(volta(papel, ur)))
            return ligados[papel]
        try:
            while e := await le(r):
                tipo, dados, cru = e
                if tipo == "describe":
                    w.write(monta("info", await self.info()))
                    await w.drain()
                    continue
                if tipo == "ping":
                    w.write(monta("pong", {"text": dados.get("text")}))
                    await w.drain()
                    continue
                if tipo == "transcribe":
                    atual = "direto" if dados.get("name") == "direto" else "asr"
                    if atual == "direto":
                        cru = monta("transcribe", {k: v for k, v in dados.items() if k != "name"})
                elif tipo.startswith("synthesize"):
                    atual = "tts"
                elif tipo == "detect":
                    atual = "wake"
                u = await para(atual or "asr")
                u.write(cru)
                await u.drain()
        except (OSError, ConnectionError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError, KeyError) as x:
            log.warning("ligacao encerrada (%s): %s", atual, x or type(x).__name__)
        finally:
            abertos = list(ligados.values())
            ligados.clear()
            for u in abertos:
                u.close()
            for t in tarefas:
                t.cancel()
            w.close()


async def principal():
    h = Hub()
    s = await asyncio.start_server(h.atende, "0.0.0.0", PORTA, limit=1 << 20)
    log.info("hub na porta %d", PORTA)
    async with s:
        await s.serve_forever()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    asyncio.run(principal())
