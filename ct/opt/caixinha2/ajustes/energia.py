"""Reiniciar a interface e reiniciar ou desligar a propria caixinha (pelo Proxmox)."""
import os
import threading

from gi.repository import GLib

from widgets import maquinas


def interface(cx):
    cx.aviso.emit("Reiniciando a interface…")
    GLib.timeout_add(700, lambda: os._exit(0))


def caixinha(cx, qual):
    def f():
        try:
            eu = next((m for m in maquinas.lista() if m["eu"]), None)
            if not eu:
                raise LookupError
            maquinas.acao(eu["tipo"], eu["id"], qual)
        except Exception as e:
            print("energia:", type(e).__name__, flush=True)
            cx.aviso.emit("O Proxmox não respondeu")
    threading.Thread(target=f, daemon=True).start()
