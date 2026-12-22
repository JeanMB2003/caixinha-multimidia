"""Abrir um arquivo que a caixinha nao mostra sozinha (pdf, documento...) no app do Linux que cuida dele."""
import re
import shlex

from gi.repository import Gio

from partes import apps


def app_de(p):
    t = Gio.content_type_guess(p, None)[0]
    for i in [Gio.AppInfo.get_default_for_type(t, False), *Gio.AppInfo.get_recommended_for_type(t)]:
        if i and i.get_commandline() and i.should_show():
            return i
    return None


def abre(p):
    """Nome do app, ou "" se nenhum abre."""
    i = app_de(p)
    if not i:
        return ""
    uri, cmd, pos = Gio.File.new_for_path(p).get_uri(), [], False
    for x in shlex.split(i.get_commandline()):
        if re.fullmatch(r"%[uUfF]", x):
            cmd.append(uri if x[1] in "uU" else p); pos = True
        elif not re.fullmatch(r"%[a-zA-Z]", x):
            cmd.append(x)
    apps.lanca(cmd if pos else cmd + [p])
    return i.get_display_name()
