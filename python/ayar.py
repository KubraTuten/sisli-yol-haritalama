"""ayarlar.ini dosyasını okur ve tek tek değer değiştirmeye yarar."""
import configparser
import re
from pathlib import Path

VARSAYILAN_YOL = Path(__file__).resolve().parent / "ayarlar.ini"


class AyarHatasi(Exception):
    pass


class Ayarlar:
    def __init__(self, yol=VARSAYILAN_YOL):
        okuyucu = configparser.ConfigParser()
        try:
            # utf-8-sig: Windows Not Defteri dosya başına işaret eklese de okunur
            okuyucu.read_string(Path(yol).read_text(encoding="utf-8-sig"))
        except (OSError, configparser.Error) as hata:
            raise AyarHatasi(f"ayarlar.ini okunamadı: {hata}")

        def al(bolum, ad):
            try:
                return okuyucu[bolum][ad].strip()
            except KeyError:
                raise AyarHatasi(f"ayarlar.ini içinde [{bolum}] {ad} satırı eksik")

        def sayi(bolum, ad, en_az=None):
            metin = al(bolum, ad)
            try:
                deger = float(metin.replace(",", "."))
            except ValueError:
                raise AyarHatasi(f"ayarlar.ini: [{bolum}] {ad} sayı olmalı, şu an '{metin}'")
            if en_az is not None and deger <= en_az:
                raise AyarHatasi(f"ayarlar.ini: [{bolum}] {ad} {en_az} değerinden büyük olmalı")
            return deger

        self.sensor_sayisi = sayi("sensor", "sensor_sayisi")
        if self.sensor_sayisi not in (0, 1, 2, 3):
            raise AyarHatasi("ayarlar.ini: [sensor] sensor_sayisi 0, 1, 2 ya da 3 olmalı")
        self.hiz = sayi("araba", "hiz_cm_s", 0)
        self.yan_uzaklik = sayi("araba", "yan_sensor_uzakligi_cm")
        self.yan_ileri = sayi("araba", "yan_sensor_ileri_cm")
        self.on_ileri = sayi("araba", "on_sensor_ileri_cm")
        self.jiro_yon = -1 if sayi("jiroskop", "yon") < 0 else 1
        self.jiro_olcek = sayi("jiroskop", "olcek", 0)
        self.duzeltme = [sayi("mesafe_duzeltme", a) for a in ("on_cm", "sag_cm", "sol_cm")]
        self.pist_genislik = sayi("pist", "genislik_cm", 0)
        self.yan_en_fazla = sayi("pist", "yan_en_fazla_cm", 0)
        self.uyari_esik = sayi("uyari", "esik_cm", 0)
        self.tepki = sayi("guvenli_hiz", "tepki_suresi_s", 0)
        self.yavaslama = sayi("guvenli_hiz", "yavaslama_m_s2", 0)
        self.en_uzun_algilama = sayi("guvenli_hiz", "en_uzun_algilama_cm", 0)
        self.adres = al("baglanti", "adres")
        self.kapi = int(sayi("baglanti", "kapi", 0))
        self.seri_port = al("baglanti", "seri_port")

    @property
    def duvar_var(self):
        """Yan duvarları ölçen bir mesafe sensörü var mı?"""
        return self.sensor_sayisi > 0

    @property
    def tek_sensor(self):
        return self.sensor_sayisi == 1

    @property
    def sol_var(self):
        return self.sensor_sayisi == 3


def deger_yaz(ad, deger, yol=VARSAYILAN_YOL):
    """Dosyadaki açıklamaları bozmadan tek bir değeri değiştirir."""
    yol = Path(yol)
    metin = yol.read_text(encoding="utf-8-sig")
    yeni, adet = re.subn(rf"(?m)^{re.escape(ad)}[ \t]*=.*$", f"{ad} = {deger}", metin)
    if adet != 1:
        raise AyarHatasi(f"ayarlar.ini içinde {ad} satırı bulunamadı")
    yol.write_text(yeni, encoding="utf-8")
