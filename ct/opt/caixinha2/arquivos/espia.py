"""Processo a parte: abre videos e musicas para saber duracao, nome e capa (um arquivo estragado nao derruba a tela).
Le um pedido por linha {"p", "img"} e responde um por linha."""
import json
import os
import sys

import gi
gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402
import io  # noqa: E402

Gst.init(None)
S = Gst.SECOND


def guarda(im, para):
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((640, 640))
    im.save(para + ".tmp", "JPEG", quality=84)
    os.replace(para + ".tmp", para)


def quadro(sink):
    a = sink.emit("try-pull-preroll", 6 * S)
    if not a:
        return None
    c, b = a.get_caps().get_structure(0), a.get_buffer()
    w, h = c.get_value("width"), c.get_value("height")
    d = b.extract_dup(0, b.get_size())
    return Image.frombytes("RGB", (w, h), d, "raw", "RGB", len(d) // h)


def ve(p, img):
    video = os.path.splitext(p)[1].lower() not in (".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aac", ".wav", ".wma", ".oga", ".aiff")
    pb = Gst.ElementFactory.make("playbin3")
    pb.set_property("uri", Gst.filename_to_uri(p))
    pb.set_property("audio-sink", Gst.ElementFactory.make("fakesink"))
    if video:
        s = Gst.ElementFactory.make("appsink")
        s.set_property("caps", Gst.Caps.from_string("video/x-raw,format=RGB,pixel-aspect-ratio=1/1"))
    else:
        s = Gst.ElementFactory.make("fakesink")
    pb.set_property("video-sink", s)
    r, tags = {"p": p, "d": 0, "t": "", "a": "", "al": "", "n": 0, "img": ""}, {}
    try:
        pb.set_state(Gst.State.PAUSED)
        ok = pb.get_state(8 * S)[0]
        if ok == Gst.StateChangeReturn.FAILURE:
            r["erro"] = True
            return r
        d = pb.query_duration(Gst.Format.TIME)
        for _ in range(20):      # mp3 sem tamanho no comeco: leva um instante para calcular
            if d[0] and d[1] > 0:
                break
            GLib.usleep(25000)
            d = pb.query_duration(Gst.Format.TIME)
        r["d"] = round(d[1] / S, 1) if d[0] else 0
        while m := pb.get_bus().pop_filtered(Gst.MessageType.TAG):
            l = m.parse_tag()
            for c, k in (("t", "title"), ("a", "artist"), ("al", "album")):
                v = l.get_string(k)
                if v[0] and not r[c]:
                    r[c] = v[1].strip()
            v = l.get_uint("track-number")
            if v[0]:
                r["n"] = v[1]
            v = l.get_sample("image")
            if v[0]:
                tags["img"] = v[1]
        if video and img:
            if r["d"] > 4 and pb.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, int(min(r["d"] * .15, 90) * S)):
                pb.get_state(6 * S)
            im = quadro(s)
            if im:
                guarda(im, img)
                r["img"] = img
        elif img and "img" in tags:
            b = tags["img"].get_buffer()
            guarda(Image.open(io.BytesIO(b.extract_dup(0, b.get_size()))), img)
            r["img"] = img
        elif img:      # sem capa dentro: a foto que veio na pasta do disco
            c = next((x for x in sorted(os.listdir(os.path.dirname(p))) if x.lower() in ("cover.jpg", "cover.png", "folder.jpg", "folder.png", "front.jpg", "capa.jpg")), None)
            if c:
                guarda(Image.open(os.path.join(os.path.dirname(p), c)), img)
                r["img"] = img
    except Exception as e:
        print("espia:", type(e).__name__, file=sys.stderr, flush=True)
    finally:
        pb.set_state(Gst.State.NULL)
    return r


if __name__ == "__main__":
    for l in sys.stdin:
        q = json.loads(l)
        print(json.dumps(ve(q["p"], q.get("img") or "")), flush=True)
