"""
Teclado da caixinha como "metodo de entrada" do sway (zwp_input_method_v2): quando um app de fora (Chromium / YT
Music...) pede texto, o sway avisa (activate) e o teclado sobe sozinho; o que se digita entra direto no campo
(commit_string), sem simular teclas. Some quando o campo perde o foco (deactivate).
Os campos da propria caixinha continuam com a regra de sempre (so com toque - teclado.py).
Liga numa conexao wayland propria (pywayland), lida no laco do GLib.
Protocolos gerados em /opt/multimidia/protocolos (python3 -m pywayland.scanner).
"""
import os
import sys

from gi.repository import GLib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class MetodoEntrada:
    def __init__(self, ao_mudar):
        """ao_mudar(ativo: bool) - um app de fora pediu (True) ou largou (False) o teclado."""
        self.ao_mudar = ao_mudar
        self.ok = False
        self.ativo = False
        self._pend = None
        self.serial = 0
        try:
            from pywayland.client import Display
            from protocolos.wayland import WlSeat
            from protocolos.input_method_unstable_v2 import ZwpInputMethodManagerV2
        except Exception as e:
            print("im: sem pywayland/protocolos:", e, flush=True)
            return
        try:
            self.d = Display()
            self.d.connect()
        except Exception as e:
            print("im: sem conexao wayland:", e, flush=True)
            return
        achou = {}

        def glob(reg, nome, iface, versao):
            if iface == "wl_seat" and "seat" not in achou:
                achou["seat"] = reg.bind(nome, WlSeat, 1)
            elif iface == "zwp_input_method_manager_v2":
                achou["mgr"] = reg.bind(nome, ZwpInputMethodManagerV2, 1)
        reg = self.d.get_registry()
        reg.dispatcher["global"] = glob
        self.d.roundtrip()
        if "mgr" not in achou or "seat" not in achou:
            print("im: compositor sem input-method-v2", flush=True)
            return
        self.im = achou["mgr"].get_input_method(achou["seat"])
        self.im.dispatcher["activate"] = lambda *_: setattr(self, "_pend", True)
        self.im.dispatcher["deactivate"] = lambda *_: setattr(self, "_pend", False)
        self.im.dispatcher["done"] = self._done
        self.im.dispatcher["unavailable"] = self._indisponivel
        for ev in ("surrounding_text", "text_change_cause", "content_type"):
            self.im.dispatcher[ev] = lambda *_: None
        self.d.roundtrip()
        self.ok = True
        GLib.io_add_watch(self.d.get_fd(), GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self._le)
        print("im: metodo de entrada registrado", flush=True)

    def _le(self, _fd, cond):
        if cond & (GLib.IO_HUP | GLib.IO_ERR):
            self.ok = False
            return False
        try:
            self.d.dispatch(block=True)
            self.d.flush()
        except Exception as e:
            print("im:", e, flush=True)
            self.ok = False
            return False
        return True

    def _done(self, *_):
        self.serial += 1
        if self._pend is not None and self._pend != self.ativo:
            self.ativo = self._pend
            GLib.idle_add(lambda a=self.ativo: (self.ao_mudar(a), False)[1])
        self._pend = None

    def _indisponivel(self, *_):
        print("im: outro metodo de entrada ja esta registrado (squeekboard?)", flush=True)
        self.ok = False

    # ---- para o teclado
    def escreve(self, txt):
        if not (self.ok and self.ativo):
            return False
        self.im.commit_string(txt)
        self.im.commit(self.serial)
        self.d.flush()
        return True

    def apaga(self):
        if not (self.ok and self.ativo):
            return False
        self.im.delete_surrounding_text(1, 0)
        self.im.commit(self.serial)
        self.d.flush()
        return True
