"""Engel uyarısının sesi. Ek kütüphane gerekmez, ses dosyasını kendisi üretir."""
import atexit
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path


def _ses_dosyasi():
    """Çok kısa aralıklı iki tonlu bip, 0,5 saniye."""
    hiz = 22050
    ornekler = bytearray()
    for i in range(hiz // 2):
        t = i / hiz
        dilim = t % 0.25
        frekans = 1000 if t < 0.25 else 1400
        guc = 0.8 * min(1, dilim / 0.005, max(0, (0.18 - dilim) / 0.005)) if dilim < 0.18 else 0
        ornekler += struct.pack("<h", int(32767 * guc * math.sin(2 * math.pi * frekans * t)))
    klasor = Path(tempfile.mkdtemp(prefix="sisli_yol_"))
    atexit.register(shutil.rmtree, klasor, True)
    yol = klasor / "uyari.wav"
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hiz)
        w.writeframes(bytes(ornekler))
    return str(yol)


class UyariSesi:
    def __init__(self):
        self._yol = _ses_dosyasi()
        self._caliyor = False
        self._oynatici = None
        if sys.platform != "win32":
            self._oynatici = next((p for p in ("afplay", "paplay", "aplay") if shutil.which(p)), None)
            threading.Thread(target=self._dongu, daemon=True).start()

    @property
    def kullanilabilir(self):
        return sys.platform == "win32" or self._oynatici is not None

    def ayarla(self, calsin):
        """Durum değişince çalar ya da susar. Her karede çağrılabilir."""
        if calsin == self._caliyor:
            return
        self._caliyor = calsin
        if sys.platform == "win32":
            import winsound
            try:
                if calsin:
                    winsound.PlaySound(self._yol, winsound.SND_FILENAME | winsound.SND_ASYNC
                                       | winsound.SND_LOOP | winsound.SND_NODEFAULT)
                else:
                    winsound.PlaySound(None, 0)
            except RuntimeError:
                pass

    def _dongu(self):           # macOS ve Linux
        while True:
            if self._caliyor and self._oynatici:
                subprocess.run([self._oynatici, self._yol], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, check=False)
            else:
                time.sleep(0.02)
