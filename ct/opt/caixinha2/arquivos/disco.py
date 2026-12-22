"""Pastas e arquivos: o que tem, de que tipo e onde a pessoa pode mexer."""
import os
import time

CASA = os.path.realpath(os.environ.get("CX_CASA") or os.path.expanduser("~"))      # os testes usam uma pasta separada
PASTAS = {"baixados": "Downloads", "imagens": "Imagens", "videos": "Vídeos", "musicas": "Músicas", "documentos": "Documentos"}
TIPOS = {
    "img": "jpg jpeg png webp gif bmp svg avif heic tif tiff", "vid": "mp4 mkv webm avi mov m4v mpg mpeg ts m2ts wmv flv 3gp ogv",
    "mus": "mp3 flac ogg opus m4a aac wav wma oga aiff", "doc": "pdf txt md odt ods odp doc docx xls xlsx ppt pptx csv rtf epub html json xml log srt vtt",
    "zip": "zip rar 7z tar gz xz zst bz2 tgz iso", "app": "flatpakref flatpakrepo flatpak deb appimage apk rpm exe msi"}
DE_EXT = {e: t for t, l in TIPOS.items() for e in l.split()}
MONTADOS = ("/media", "/run/media")
DE_PENDRIVE = {"vfat", "exfat", "ntfs", "ntfs3", "fuseblk", "ext4", "ext3", "ext2", "btrfs", "xfs", "f2fs", "hfsplus", "udf", "iso9660"}


def tipo(p, pasta=False):
    return "pasta" if pasta else DE_EXT.get(os.path.splitext(p)[1][1:].lower(), "arq")


def pasta(chave):
    p = os.path.join(CASA, PASTAS[chave])
    os.makedirs(p, exist_ok=True)
    return p


def pendrives():
    """Discos de verdade montados em /media ou /run/media."""
    r = []
    try:
        with open("/proc/self/mounts") as f:
            for l in f:
                if l.split()[2] not in DE_PENDRIVE:
                    continue
                p = l.split()[1].replace("\\040", " ")
                if p.startswith(tuple(m + "/" for m in MONTADOS)) and os.access(p, os.R_OK | os.X_OK) and p not in r:
                    r.append(p)
    except OSError:
        pass
    return r


def raizes():
    return [CASA] + pendrives()


def raiz_de(p):
    """A raiz (memoria ou pendrive) onde o caminho esta, ou None se a pessoa nao mexe ali."""
    r = os.path.realpath(os.path.dirname(p) if os.path.islink(p) else p)
    return next((x for x in raizes() if r == x or r.startswith(x + "/")), None)


def pode_mexer(p):
    """Dentro da memoria ou de um pendrive, sem ser a propria raiz, uma das pastas principais nem algo escondido do sistema."""
    r = raiz_de(p)
    if not r or not os.path.lexists(p) or os.path.realpath(p) in raizes():
        return False
    rel = os.path.relpath(os.path.join(os.path.realpath(os.path.dirname(p)), os.path.basename(p)), r)
    return not rel.startswith(".") and not (r == CASA and rel in PASTAS.values())


def bytes_txt(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or u == "TB":
            return f"{n:.0f} {u}" if n >= 100 or u == "B" else f"{n:.1f} {u}".replace(".", ",").replace(",0 ", " ")
        n /= 1000


def quando(t):
    d, h = time.localtime(t), time.localtime()
    if d[:3] == h[:3]:
        return time.strftime("%H:%M", d)
    if time.localtime(time.time() - 86400)[:3] == d[:3]:
        return "ontem"
    m = "jan fev mar abr mai jun jul ago set out nov dez".split()[d.tm_mon - 1]
    return f"{d.tm_mday} {m}" + ("" if d.tm_year == h.tm_year else f" {d.tm_year}")


def ficha(p, st=None):
    try:
        st = st or os.stat(p)
        dir_ = os.path.isdir(p)
    except OSError:
        return None
    t = tipo(p, dir_)
    f = {"p": p, "n": os.path.basename(p), "t": t, "b": 0 if dir_ else st.st_size, "m": st.st_mtime, "q": quando(st.st_mtime)}
    if dir_:
        try:
            n = sum(not x.startswith(".") for x in os.listdir(p))
            f["g"] = "vazia" if not n else "1 item" if n == 1 else f"{n} itens"
        except OSError:
            f["g"] = "sem acesso"
    else:
        f["g"] = bytes_txt(st.st_size)
    return f


def lista(p):
    with os.scandir(p) as it:
        nomes = [e.path for e in it if not e.name.startswith(".")]
    return [f for f in map(ficha, nomes) if f]


def anda(base=None, limite=60000):
    """Todos os arquivos (sem os escondidos), um por um: (caminho, stat)."""
    n = 0
    for r, ds, fs in os.walk(base or CASA):
        ds[:] = [d for d in ds if not d.startswith(".") and not os.path.islink(os.path.join(r, d))]
        for x in fs:
            if x.startswith("."):
                continue
            p = os.path.join(r, x)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            n += 1
            if n > limite:
                return
            yield p, st


ORDENS = {"nome": lambda f: (f["t"] != "pasta", f["n"].lower()), "data": lambda f: (f["t"] != "pasta", -f["m"]),
          "tamanho": lambda f: (f["t"] != "pasta", -f["b"]), "tipo": lambda f: (f["t"] != "pasta", f["t"], f["n"].lower())}
