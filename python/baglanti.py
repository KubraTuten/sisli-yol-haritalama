"""Veri kaynakları: kablosuz ağ, USB kablosu ve kayıt dosyası.

Hepsi aynı biçimde kullanılır: oku() gelen satırları verir, gonder() komut yollar.
"""
import queue
import socket
import threading
import time


class _Kaynak:
    ad = ""

    def __init__(self):
        self._kuyruk = queue.Queue()
        self._acik = True
        self.hata = ""

    def oku(self):
        """Bekleyen (geliş anı, satır) çiftlerini döndürür. Beklemez."""
        satirlar = []
        while True:
            try:
                satirlar.append(self._kuyruk.get_nowait())
            except queue.Empty:
                return satirlar

    def gonder(self, komut):
        pass

    def kapat(self):
        self._acik = False

    def _baslat(self, hedef):
        threading.Thread(target=hedef, daemon=True).start()


class KablosuzKaynak(_Kaynak):
    """ESP32'ye her saniye MERHABA der. ESP32 paketleri bu adrese yollar."""
    ad = "kablosuz ağ"

    def __init__(self, adres, kapi):
        super().__init__()
        self._hedef = (adres, kapi)
        self._soket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._soket.bind(("", 0))
        self._soket.settimeout(0.2)
        self._baslat(self._dongu)

    def _dongu(self):
        son_selam = -10.0
        while self._acik:
            simdi = time.monotonic()
            if simdi - son_selam >= 1:
                son_selam = simdi
                self.gonder("MERHABA")
            try:
                veri, _ = self._soket.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:          # Windows, karşı taraf kapalıyken bu hatayı verir
                time.sleep(0.05)
                continue
            self._kuyruk.put((time.monotonic(), veri.decode("ascii", "replace")))
        self._soket.close()

    def gonder(self, komut):
        try:
            self._soket.sendto(komut.encode("ascii"), self._hedef)
            self.hata = ""
        except OSError:
            self.hata = "Ağa ulaşılamıyor. Laptop SisliYol ağına bağlı mı?"


class SeriKaynak(_Kaynak):
    """USB kablosu ile bağlantı. pyserial gerekir: pip install pyserial"""
    ad = "USB kablosu"
    _TANINAN = {0x10C4, 0x1A86, 0x0403, 0x303A}   # yaygın USB seri çevirici üreticileri

    def __init__(self, port=""):
        super().__init__()
        try:
            import serial
            from serial.tools import list_ports
        except ImportError:
            raise SystemExit("Kablo ile bağlantı için önce şunu çalıştırın: pip install pyserial")
        self._serial, self._list_ports = serial, list_ports
        self._port, self._baglanti = port, None
        self._baslat(self._dongu)

    def _port_bul(self):
        if self._port:
            return self._port
        portlar = list(self._list_ports.comports())
        uygun = [p for p in portlar if p.vid in self._TANINAN] or [p for p in portlar if p.vid]
        return uygun[0].device if uygun else None

    def _dongu(self):
        while self._acik:
            port = self._port_bul()
            if port is None:
                self.hata = "USB'de ESP32 görünmüyor. Kablo ve sürücüyü kontrol edin."
                time.sleep(1)
                continue
            try:
                with self._serial.Serial(port, 115200, timeout=0.2) as s:
                    self._baglanti, self.hata = s, ""
                    tampon = b""
                    while self._acik:
                        tampon += s.read(max(1, s.in_waiting))
                        *satirlar, tampon = tampon.split(b"\n")
                        for satir in satirlar:
                            self._kuyruk.put((time.monotonic(), satir.decode("ascii", "replace")))
            except (OSError, self._serial.SerialException):
                self.hata = f"{port} açılamadı. Arduino IDE seri ekranı açıksa kapatın."
                time.sleep(1)
            finally:
                self._baglanti = None

    def gonder(self, komut):
        if self._baglanti is not None:
            try:
                self._baglanti.write((komut + "\n").encode("ascii"))
            except (OSError, self._serial.SerialException):
                pass


def kayit_satirlari(yol):
    """Kayıt dosyasındaki (an, tür, içerik) üçlülerini sırayla verir."""
    with open(yol, encoding="utf-8") as dosya:
        for satir in dosya:
            parca = satir.rstrip("\n").split(";", 2)
            if len(parca) == 3:
                try:
                    yield float(parca[0]), parca[1], parca[2]
                except ValueError:
                    continue


def kayit_suresi(yol):
    """Son turda arabanın hareketli olduğu süre, saniye (BOŞLUK ile kalkış ve duruş arası)."""
    sure, kalkis, an = 0.0, None, 0.0
    for an, tur, icerik in kayit_satirlari(yol):
        if tur != "OLAY":
            continue
        if icerik == "SIFIRLA":
            sure, kalkis = 0.0, an if kalkis is not None else None
        elif icerik == "BASLA" and kalkis is None:
            kalkis = an
        elif icerik == "DUR" and kalkis is not None:
            sure, kalkis = sure + an - kalkis, None
    return sure + (an - kalkis if kalkis is not None else 0.0)


class KayitKaynagi(_Kaynak):
    """Eski bir turu aynı hızda yeniden oynatır. Olaylar 'OLAY,...' satırı olarak gelir."""
    ad = "kayıt"

    def __init__(self, yol):
        super().__init__()
        self._satirlar = list(kayit_satirlari(yol))
        if not self._satirlar:
            raise SystemExit(f"Kayıt dosyası boş ya da okunamadı: {yol}")
        self._baslat(self._dongu)

    def _dongu(self):
        ilk, basla = self._satirlar[0][0], time.monotonic()
        for an, tur, icerik in self._satirlar:
            bekle = basla + (an - ilk) - time.monotonic()
            if bekle > 0:
                time.sleep(bekle)
            if not self._acik:
                return
            self._kuyruk.put((time.monotonic(), icerik if tur == "PAKET" else f"OLAY,{icerik}"))
