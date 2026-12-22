"""Som ao vivo de uma camera, num processo a parte: se a rede cair, a tela nem percebe."""
import subprocess

from nucleo import frigate


class SomDaCamera:
    def __init__(self):
        self.cam, self.p = "", None

    def poe(self, cam):
        if self.p:
            self.p.kill()
            self.p.wait()
            self.p = None
        u = frigate.Cameras.stream(cam) if cam else None
        self.cam = cam if u else ""
        if u:
            self.p = subprocess.Popen(["gst-launch-1.0", "-q", "rtspsrc", "location=" + u.replace("rtspt://", "rtsp://", 1), "protocols=tcp", "latency=200", "!", "application/x-rtp,media=audio", "!",
                                       "decodebin", "!", "audioconvert", "!", "audioresample", "!", "pulsesink"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def vivo(self):
        return bool(self.p) and self.p.poll() is None
