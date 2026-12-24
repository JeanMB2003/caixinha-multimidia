"""Ajustes do microfone e da palavra para a tela da caixinha, pela ligacao que o quiron-voz ja tem com o programa de voz.
Soquete em linhas JSON: manda {"estados": {chave: {v, ops, min, max, passo}}} ao ligar e a cada mudanca; recebe {"poe": chave, "v": valor}.
Se algo aqui falhar, a voz continua."""
import asyncio
import json
import os

NADA = "no_wake_word"
CHAVES = {"agc": "mic_gain", "ruido": "mic_noise", "volume": "mic_volume", "pensa": "thinking_sound"}
PASSO = {"agc": 1, "volume": 5, "sens1": .05}
PREF = os.environ.get("QUIRON_VOZ_PREF", "/var/lib/voz/preferences.json")


def soquete():
    return os.environ.get("QUIRON_VOZ_AJUSTES") or os.path.join(os.environ.get("RUNTIME_DIRECTORY", "/run/quiron-voz"), "ajustes.sock")


def lugar():
    """A sensibilidade e por lugar: uma palavra so pode estar no segundo. -> 1 ou 2"""
    try:
        with open(PREF, encoding="utf8") as f:
            a = json.load(f).get("active_wake_words") or []
    except (OSError, ValueError, AttributeError):
        a = []
    return 2 if len(a) > 1 and not a[0] and a[1] else 1


class Ajustes:
    def __init__(self, cli):
        self.cli, self.ents, self.val, self.gente, self.nomes, self.ativas = cli, {}, {}, set(), {}, []

    async def le_palavras(self):
        c = await self.cli.get_voice_assistant_configuration(5)
        self.nomes, self.ativas = {w.id: w.wake_word for w in c.available_wake_words}, list(c.active_wake_words)

    def estados(self):
        out, sens = {}, f"wake_word_{lugar()}_sensitivity"
        for k, o in {**CHAVES, "sens1": sens}.items():
            e = self.ents.get(o)
            if e and e.key in self.val:
                v = self.val[e.key]
                out[k] = {"v": ("on" if v else "off") if isinstance(v, bool) else round(v, 3) if isinstance(v, float) else v, "ops": list(getattr(e, "options", None) or []),
                          "min": getattr(e, "min_value", 0), "max": getattr(e, "max_value", 1), "passo": PASSO.get(k, 1)}
        if self.nomes:
            ops = [NADA, *dict.fromkeys(self.nomes.values())]
            for i, k in enumerate(("palavra1", "palavra2")):
                out[k] = {"v": self.nomes.get(self.ativas[i], NADA) if i < len(self.ativas) else NADA, "ops": ops}
        return out

    def conta(self, erro="", so=None):
        l = (json.dumps({"estados": self.estados(), **({"erro": erro} if erro else {})}, ensure_ascii=False) + "\n").encode()
        for w in [so] if so else list(self.gente):
            if not w.is_closing() and w.transport.get_write_buffer_size() < 1 << 18:
                w.write(l)

    def chegou(self, s):
        if hasattr(s, "state") and self.val.get(s.key) != s.state:
            self.val[s.key] = s.state
            self.conta()

    async def poe(self, k, v):
        if k in ("palavra1", "palavra2"):
            i, ids = int(k[-1]) - 1, {n: w for w, n in reversed(self.nomes.items())}
            if v != NADA and v not in ids:
                raise ValueError("palavra")
            duas = (self.ativas + [None, None])[:2]
            duas[i] = None if v == NADA else ids[v]
            await self.cli.set_voice_assistant_configuration(list(dict.fromkeys(x for x in duas if x)))
            await asyncio.sleep(.3)
            await self.le_palavras()
            return self.conta()
        e = self.ents.get(f"wake_word_{lugar()}_sensitivity" if k == "sens1" else CHAVES.get(k, ""))
        if not e:
            raise ValueError("chave")
        if k == "pensa":
            self.cli.switch_command(e.key, bool(v))
        elif k == "ruido":
            if v not in e.options:
                raise ValueError("opcao")
            self.cli.select_command(e.key, v)
        else:
            self.cli.number_command(e.key, max(e.min_value, min(e.max_value, float(v))))

    async def atende(self, r, w):
        self.gente.add(w)
        try:
            self.conta(so=w)
            while l := await r.readline():
                try:
                    d = json.loads(l)
                    await self.poe(d["poe"], d.get("v"))
                except (ValueError, KeyError, TypeError, AttributeError):
                    self.conta("Esse ajuste não foi aceito", w)
                except Exception as x:      # o programa de voz demorou ou caiu
                    print("ajustes da voz:", type(x).__name__, flush=True)
                    self.conta("O programa de voz não respondeu", w)
        except (OSError, ValueError):
            pass
        finally:
            self.gente.discard(w)
            w.close()


async def cuida(cli):
    """Vive enquanto a ligacao viver; quem chama cancela."""
    srv, c = None, soquete()
    try:
        a = Ajustes(cli)
        a.ents = {e.object_id: e for e in (await cli.list_entities_services())[0]}
        await a.le_palavras()
        cli.subscribe_states(a.chegou)
        if os.path.exists(c):
            os.unlink(c)
        srv = await asyncio.start_unix_server(a.atende, c, limit=1 << 16)
        os.chmod(c, 0o600)
        await asyncio.Event().wait()
    except Exception as e:
        print("ajustes da voz:", type(e).__name__, flush=True)
    finally:
        if srv:
            srv.close()
            for w in list(a.gente):
                w.close()
            if os.path.exists(c):
                os.unlink(c)
