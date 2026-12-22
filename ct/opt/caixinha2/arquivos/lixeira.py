"""Lixeira no padrao do Linux (a mesma do Dolphin). Some sozinho depois de 30 dias."""
import errno
import os
import shutil
import time
from urllib.parse import quote, unquote

from arquivos import disco

DIAS = 30


def _da(raiz):
    return os.path.join(disco.CASA, ".local/share/Trash") if raiz == disco.CASA else os.path.join(raiz, f".Trash-{os.getuid()}")


def _livre(pasta, nome):
    b, e = os.path.splitext(nome)
    n, k = nome, 2
    while os.path.lexists(os.path.join(pasta, n)):
        n, k = f"{b} ({k}){e}", k + 1
    return n


def joga(p):
    """Manda um arquivo ou pasta para a lixeira. Devolve a ficha dele la."""
    if not disco.pode_mexer(p):
        raise PermissionError("essa pasta não pode ser apagada")
    p = os.path.join(os.path.realpath(os.path.dirname(p)), os.path.basename(p))
    raiz = disco.raiz_de(p)
    lx = _da(raiz)
    for s in ("files", "info"):
        os.makedirs(f"{lx}/{s}", mode=0o700, exist_ok=True)
    nome = os.path.basename(p)
    while True:
        nome = _livre(f"{lx}/files", nome)
        try:
            fd = os.open(f"{lx}/info/{nome}.trashinfo", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            break
        except FileExistsError:      # sobrou so o papelzinho de outro: usa o proximo nome
            nome = _livre(f"{lx}/info", nome + ".trashinfo").removesuffix(".trashinfo")
    guarda = p if raiz == disco.CASA else os.path.relpath(p, raiz)
    with os.fdopen(fd, "w") as f:
        f.write(f"[Trash Info]\nPath={quote(guarda)}\nDeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
    try:
        os.rename(p, f"{lx}/files/{nome}")
    except OSError as e:
        os.unlink(f"{lx}/info/{nome}.trashinfo")
        if e.errno == errno.EXDEV:
            raise OSError("está em outro disco") from e
        raise
    return f"{lx}/files/{nome}"


def _papel(lx, nome, raiz):
    de, t = "", 0
    try:
        with open(f"{lx}/info/{nome}.trashinfo") as f:
            for l in f:
                k, _, v = l.strip().partition("=")
                if k == "Path":
                    de = unquote(v)
                elif k == "DeletionDate":
                    t = time.mktime(time.strptime(v[:19], "%Y-%m-%dT%H:%M:%S"))
    except (OSError, ValueError):
        pass
    return (de if de.startswith("/") or not de else os.path.join(raiz, de)), t


def itens():
    r = []
    for raiz in disco.raizes():
        lx = _da(raiz)
        try:
            nomes = os.listdir(f"{lx}/files")
        except OSError:
            continue
        for n in nomes:
            f = disco.ficha(f"{lx}/files/{n}") or {"p": f"{lx}/files/{n}", "n": n, "t": "arq", "b": 0, "m": 0, "q": "", "g": ""}
            de, t = _papel(lx, n, raiz)
            f.update(n=os.path.basename(de) or n, de=de, quando=t or f["m"])
            f["dias"] = max(0, DIAS - int((time.time() - f["quando"]) / 86400)) if t else DIAS
            r.append(f)
    return sorted(r, key=lambda f: -f["quando"])


def conta():
    n = 0
    for raiz in disco.raizes():
        try:
            n += len(os.listdir(_da(raiz) + "/files"))
        except OSError:
            pass
    return n


def _dentro(p):
    """So o que esta mesmo dentro de uma lixeira."""
    return any(os.path.dirname(p) == _da(r) + "/files" for r in disco.raizes()) and os.path.lexists(p)


def _tira_papel(p):
    try:
        os.unlink(os.path.join(os.path.dirname(os.path.dirname(p)), "info", os.path.basename(p) + ".trashinfo"))
    except OSError:
        pass


def recupera(p):
    """Volta para onde estava. Se ja tem outro com o mesmo nome la, volta com (2)."""
    f = next((x for x in itens() if x["p"] == p), None)
    if not f or not _dentro(p):
        raise FileNotFoundError("não está mais na lixeira")
    pasta = os.path.dirname(f["de"]) if f["de"] and disco.raiz_de(os.path.dirname(f["de"])) else disco.pasta("documentos")
    os.makedirs(pasta, exist_ok=True)
    para = os.path.join(pasta, _livre(pasta, f["n"]))
    shutil.move(p, para)
    _tira_papel(p)
    return para


def _some(p):
    if not _dentro(p):
        return
    if os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p)
    else:
        os.unlink(p)
    _tira_papel(p)


def esvazia(so=None):
    """Apaga de vez: tudo, ou so os da lista."""
    ruins = 0
    for f in itens():
        if so is None or f["p"] in so:
            try:
                _some(f["p"])
            except OSError as e:
                ruins += 1
                print("lixeira:", type(e).__name__, flush=True)
    return ruins


def velhos():
    """Os que ja passaram dos 30 dias (so com data conhecida)."""
    esvazia({f["p"] for f in itens() if f["quando"] and time.time() - f["quando"] > DIAS * 86400})
