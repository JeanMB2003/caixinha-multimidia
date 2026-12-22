"""Uso do servidor (Proxmox, placa de video e temperatura) para o card do Relogio."""
from nucleo import sistema


class Servidor:
    px = None

    def le(self):
        d = {"ok": False, "sub": "sem conexão com o Proxmox", "itens": []}
        try:
            self.px = self.px or sistema.Proxmox()
            no, g, t = self.px.req(f"/nodes/{self.px.node}/status"), sistema.nvidia(), sistema.temp_cpu()
            m = no.get("memory") or {}
            usa, tot = m.get("used", 0), m.get("total") or 1
            carga = str((no.get("loadavg") or ["–"])[0]).replace(".", ",")[:3]
            d = {"ok": True, "sub": f"{self.px.node} · ligado há {sistema.dur(no.get('uptime', 0))}", "itens": [
                {"n": "CPU", "v": 100 * no.get("cpu", 0), "a": f"{t:.0f} °C" if t else "", "b": f"carga {carga}"},
                {"n": "RAM", "v": 100 * usa / tot, "a": f"{usa / 1024 ** 3:.1f}/{tot / 1024 ** 3:.0f} GB".replace(".", ","), "b": ""},
                {"n": "GPU", "v": g["uso"] if g else 0, "a": g["nome"].replace(" 6GB", "") if g else "sem leitura",
                 "b": f"{g['temp']:.0f} °C" if g else ""}]}
        except Exception as e:
            print("servidor:", type(e).__name__, flush=True)
        return d
