/*
  SİSLİ HAVADA YOL HARİTALANDIRMA - ESP-12 (ESP8266) ana kodu

  ESP32 yerine NodeMCU ya da Wemos D1 mini gibi ESP-12'li bir kart kullanılıyorsa bu yüklenir.
  ESP32 sürümü sisli_yol klasöründedir. Python programı ikisiyle de değişmeden çalışır.
  Hatasız derlendi, gerçek kartta DENENMEDİ.

  Ne yapar?
  1. Öndeki kızılötesi sensörü okur. Bu sensör yalnızca "engel var / yok" der, mesafe ölçmez.
     HC-SR04 mesafe sensörünü 60 milisaniyede bir tetikler (1. turda sağda, 2. turda solda).
  2. MPU6050 jiroskopundan dönme hızını okur, toplayarak dönüş açısını bulur.
  3. Her ölçümden sonra numaralı bir paket yollar (saniyede yaklaşık 16 paket).
     Paket hem kablosuz ağdan hem USB kablosundan gider. Kablo yedek yoldur.

  Kart kendi kablosuz ağını kurar. İnternet gerekmez.

  Paket biçimi (tek satır):
  SIS,no,ms,yeni,on,sag,sol,aci,donme,durum,kizilotesi*KK
    no     paket numarası             ms     açılıştan beri geçen milisaniye
    yeni   bu pakette tazelenen mesafe sensörü: 1 HC-SR04, -1 yok
    on, sag, sol  santimetre, yankı yoksa -1. HC-SR04 hep "sag" alanındadır
    aci    toplam dönüş açısı, derece donme  dönme hızı, derece/saniye
    durum  0 jiroskop yok, 1 hazır, 2 ölçü alıyor (araba durmalı), 3 ölçü alınırken araba kıpırdadı
    kizilotesi  1 engel var, 0 engel algılanmadı, -1 sensör takılı değil
    KK     hata denetimi (yıldızdan önceki karakterlerin XOR değeri, onaltılık)

  Kütüphane kurmak gerekmez. Yalnızca "esp8266 by ESP8266 Community" kart paketi (3.x) gerekir.
  Kart seçimi ve bağlantı tablosu: donanim/ESP12_REHBERI.md
*/
#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>

// ===================== AYARLAR (gerekirse yalnızca burası değişir) =====================
const char* AG_ADI    = "SisliYol";
const char* AG_SIFRE  = "sisliyol26";   // en az 8 karakter olmalı
const int   AG_KANALI = 6;              // ortam kalabalıksa 1 ya da 11 deneyin
const uint16_t KAPI   = 4210;

const bool KIZILOTESI_VAR = true;       // önde kızılötesi sensör takılı mı
const int KIZILOTESI_PINI = 13;         // kartta D7. Sensörün VCC ucu 3V3'e bağlanır, 5V'a değil
const int KIZILOTESI_ESIK = 25;         // ölçümlerin en az yüzde kaçı "engel" derse engel sayılsın

// HC-SR04 sayısı: 0 yok, 1 var. Bu kartta yeterli uygun pin olmadığı için en fazla 1.
const int SENSOR_SAYISI = 1;
const int TETIK_PINI = 14;              // kartta D5, HC-SR04 TRIG
const int YANKI_PINI = 12;              // kartta D6, HC-SR04 ECHO. DİKKAT: gerilim bölücü olmalı
const int SDA_PINI = 4;                 // kartta D2
const int SCL_PINI = 5;                 // kartta D1
const int LED_PINI = 2;                 // kart üstü mavi ışık (D4). LOW verilince yanar

const unsigned long SENSOR_ARASI_MS = 60;
// =======================================================================================

const unsigned long EN_UZUN_YANKI_US = 23500;  // yaklaşık 400 santimetre
const float US_BASINA_CM = 0.0343f / 2.0f;     // ses hızı, gidiş ve dönüş

static_assert(SENSOR_SAYISI == 0 || SENSOR_SAYISI == 1, "ESP-12 surumunde en fazla 1 HC-SR04 olur");

const int SAG = 1;             // HC-SR04'ün paketteki yeri: 0 ön, 1 sağ, 2 sol

volatile uint32_t yankiBasi;
volatile uint32_t yankiSuresi;
volatile bool     yankiBitti;

WiFiUDP udp;
struct Dinleyici { IPAddress adres; uint16_t kapi; unsigned long sonMs; bool etkin; };
Dinleyici dinleyiciler[3];

float mesafe[3] = {-1, -1, -1};
uint32_t paketNo = 0;
int adim = 0;
bool tetiklendi = false;       // sonucu beklenen bir ölçüm var mı
unsigned long sonTetikMs = 0;
int kizilotesi = -1;
uint32_t kizilotesiToplam = 0, kizilotesiEngel = 0;

int mpuAdresi = 0;
int durum = 0;
float aci = 0, donme = 0, sapma = 0;
unsigned long sonJiroUs = 0, sonMpuDenemeMs = 0;
int jiroHata = 0;
int olcuSayisi = 0, olcuDeneme = 0;
float olcuToplam = 0, olcuEnAz = 0, olcuEnCok = 0;
const int OLCU_HEDEFI = 400;   // 5 milisaniyede bir okuma: yaklaşık 2 saniye

// ---------------------------------------------------------------- mesafe sensörleri
void IRAM_ATTR yankiDegisti() {
  uint32_t simdi = micros();
  if (digitalRead(YANKI_PINI)) {
    yankiBasi = simdi;
  } else if (yankiBasi != 0) {
    yankiSuresi = simdi - yankiBasi;
    yankiBitti = true;
  }
}

void tetikle() {
  yankiBasi = 0;
  yankiBitti = false;
  // Yankı hattı hâlâ yüksekse sensör önceki ölçümü bitirmemiştir, bu turu atla.
  if (digitalRead(YANKI_PINI)) return;
  digitalWrite(TETIK_PINI, HIGH);
  delayMicroseconds(12);
  digitalWrite(TETIK_PINI, LOW);
}

float sonucuAl() {
  if (!yankiBitti) return -1;
  uint32_t sure = yankiSuresi;
  if (sure < 100 || sure > EN_UZUN_YANKI_US) return -1;
  return sure * US_BASINA_CM;
}

// ---------------------------------------------------------------- kızılötesi engel sensörü
void kizilotesiyiIzle() {
  if (!KIZILOTESI_VAR) return;
  kizilotesiToplam++;
  if (digitalRead(KIZILOTESI_PINI) == LOW) kizilotesiEngel++;   // sensör engel görünce 0 volt verir
}

// Çıkış titreyebilir. Tek okumaya değil, son 60 milisaniyedeki okumaların yüzdesine bakılır.
void kizilotesiyiBitir() {
  if (!KIZILOTESI_VAR || kizilotesiToplam == 0) return;
  kizilotesi = kizilotesiEngel * 100 >= kizilotesiToplam * KIZILOTESI_ESIK ? 1 : 0;
  kizilotesiToplam = kizilotesiEngel = 0;
}

// ---------------------------------------------------------------- jiroskop
bool mpuYaz(uint8_t yazmac, uint8_t deger) {
  Wire.beginTransmission(mpuAdresi);
  Wire.write(yazmac);
  Wire.write(deger);
  return Wire.endTransmission() == 0;
}

void olcuyuBaslat() {
  olcuSayisi = 0;
  olcuToplam = 0;
  durum = 2;
}

void mpuBaslat() {
  durum = 0;
  mpuAdresi = 0;
  const int adaylar[] = {0x68, 0x69};
  for (int a : adaylar) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { mpuAdresi = a; break; }
  }
  if (mpuAdresi == 0) return;
  bool tamam = mpuYaz(0x6B, 0x01);        // uykudan uyandır
  delay(20);
  tamam = mpuYaz(0x1A, 0x03) && tamam;    // titreşim süzgeci, yaklaşık 42 hertz
  tamam = mpuYaz(0x1B, 0x08) && tamam;    // ölçüm aralığı: saniyede artı eksi 500 derece
  if (!tamam) return;
  jiroHata = 0;
  olcuDeneme = 0;
  sonJiroUs = micros();
  olcuyuBaslat();
}

bool jiroOku(float &derecePerSaniye) {
  Wire.beginTransmission(mpuAdresi);
  Wire.write(0x47);                       // Z ekseni dönme hızı
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(mpuAdresi, 2) != 2) return false;
  int yuksek = Wire.read();
  int dusuk = Wire.read();
  int16_t ham = (int16_t)((yuksek << 8) | dusuk);
  derecePerSaniye = ham / 65.5f;
  return true;
}

void jiroskopuIsle() {
  if (durum == 0) {
    if (millis() - sonMpuDenemeMs >= 1000) {   // kablo sonradan takılırsa kendini toparlasın
      sonMpuDenemeMs = millis();
      mpuBaslat();
    }
    return;
  }
  unsigned long simdi = micros();
  if (simdi - sonJiroUs < 5000) return;
  float dt = (simdi - sonJiroUs) / 1000000.0f;
  float ham;
  if (!jiroOku(ham)) {
    // sonJiroUs değişmez: bağlantı düzelince aradaki süre de hesaba girer
    if (++jiroHata > 50) { durum = 0; donme = 0; }
    delay(1);
    return;
  }
  jiroHata = 0;
  sonJiroUs = simdi;

  if (durum == 2) {                             // sapma ölçülüyor
    if (olcuSayisi == 0) { olcuEnAz = ham; olcuEnCok = ham; }
    olcuEnAz = min(olcuEnAz, ham);
    olcuEnCok = max(olcuEnCok, ham);
    olcuToplam += ham;
    donme = 0;
    if (++olcuSayisi >= OLCU_HEDEFI) {
      sapma = olcuToplam / olcuSayisi;
      bool kipirdadi = (olcuEnCok - olcuEnAz) > 4.0f;
      if (kipirdadi && ++olcuDeneme < 5) olcuyuBaslat();
      else durum = kipirdadi ? 3 : 1;
    }
    return;
  }
  donme = ham - sapma;
  aci += donme * dt;
}

// ---------------------------------------------------------------- iletişim
void paketYolla(int yeni) {
  char govde[110];
  int n = snprintf(govde, sizeof(govde), "SIS,%lu,%lu,%d,%.1f,%.1f,%.1f,%.2f,%.2f,%d,%d",
                   (unsigned long)++paketNo, millis(), yeni,
                   mesafe[0], mesafe[1], mesafe[2], aci, donme, durum, kizilotesi);
  if (n <= 0 || n >= (int)sizeof(govde)) return;
  uint8_t denetim = 0;
  for (int i = 0; i < n; i++) denetim ^= (uint8_t)govde[i];
  char satir[120];
  snprintf(satir, sizeof(satir), "%s*%02X", govde, denetim);

  Serial.println(satir);
  for (Dinleyici &d : dinleyiciler) {
    if (!d.etkin) continue;
    if (millis() - d.sonMs > 10000) { d.etkin = false; continue; }
    if (udp.beginPacket(d.adres, d.kapi)) {
      udp.print(satir);
      udp.endPacket();
    }
  }
}

void komutuUygula(const char* komut) {
  // Tanınmayan komutlar (örneğin yalnızca benzetimin kullandıkları) sessizce geçilir.
  if (strncmp(komut, "KALIBRE", 7) == 0 && durum != 0) {
    olcuDeneme = 0;
    olcuyuBaslat();
  }
}

void dinleyiciyiKaydet(IPAddress adres, uint16_t kapi) {
  int bos = -1;
  for (int i = 0; i < 3; i++) {
    Dinleyici &d = dinleyiciler[i];
    if (d.etkin && d.adres == adres && d.kapi == kapi) { d.sonMs = millis(); return; }
    if (!d.etkin && bos < 0) bos = i;
  }
  if (bos < 0) return;
  dinleyiciler[bos].adres = adres;
  dinleyiciler[bos].kapi = kapi;
  dinleyiciler[bos].sonMs = millis();
  dinleyiciler[bos].etkin = true;
}

void gelenleriOku() {
  int boy;
  while ((boy = udp.parsePacket()) > 0) {
    char tampon[33];
    int n = udp.read(tampon, 32);
    if (n < 0) n = 0;
    tampon[n] = 0;
    dinleyiciyiKaydet(udp.remoteIP(), udp.remotePort());  // laptop "MERHABA" der, biz ona yollarız
    komutuUygula(tampon);
  }
  static char satir[33];
  static int uzunluk = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      satir[uzunluk] = 0;
      if (uzunluk > 0) komutuUygula(satir);
      uzunluk = 0;
    } else if (uzunluk < 32) {
      satir[uzunluk++] = c;
    }
  }
}

// ---------------------------------------------------------------- kurulum ve döngü
void setup() {
  Serial.begin(115200);
  pinMode(LED_PINI, OUTPUT);
  digitalWrite(LED_PINI, HIGH);           // sönük başla
  if (KIZILOTESI_VAR) pinMode(KIZILOTESI_PINI, INPUT);
  if (SENSOR_SAYISI == 1) {
    pinMode(TETIK_PINI, OUTPUT);
    digitalWrite(TETIK_PINI, LOW);
    pinMode(YANKI_PINI, INPUT);
    attachInterrupt(digitalPinToInterrupt(YANKI_PINI), yankiDegisti, CHANGE);
  }
  Wire.begin(SDA_PINI, SCL_PINI);
  Wire.setClock(400000);
  Wire.setClockStretchLimit(2000);        // jiroskop kablosu çıkarsa kod uzun süre takılmasın

  WiFi.persistent(false);                 // ağ ayarı her açılışta buradan gelsin
  WiFi.mode(WIFI_AP);
  // Bu adres python/ayarlar.ini içindeki adresle aynı olmalı
  const IPAddress adres(192, 168, 4, 1);
  WiFi.softAPConfig(adres, adres, IPAddress(255, 255, 255, 0));
  bool agTamam = WiFi.softAP(AG_ADI, AG_SIFRE, AG_KANALI);
  WiFi.setSleepMode(WIFI_NONE_SLEEP);
  udp.begin(KAPI);

  Serial.println();
  Serial.printf("Kablosuz ag: %s (%s)\n", AG_ADI, agTamam ? "acik" : "ACILAMADI");
  Serial.print("Kart adresi: ");
  Serial.println(WiFi.softAPIP());
  mpuBaslat();
  Serial.println(durum == 0 ? "MPU6050 BULUNAMADI, kablolari kontrol edin"
                            : "MPU6050 bulundu. 2 saniye arabayi oynatmayin");
}

void loop() {
  jiroskopuIsle();
  gelenleriOku();
  kizilotesiyiIzle();

  if (millis() - sonTetikMs >= SENSOR_ARASI_MS) {
    int yeni = tetiklendi ? SAG : -1;
    if (tetiklendi) mesafe[SAG] = sonucuAl();

    adim++;
    sonTetikMs = millis();
    if (SENSOR_SAYISI == 1) {
      tetikle();
      tetiklendi = true;
    }

    kizilotesiyiBitir();
    if (yeni >= 0 || SENSOR_SAYISI == 0) paketYolla(yeni);
    // Işık: hazırsa sürekli yanar, sapma ölçülürken yanıp söner, jiroskop yoksa sönük
    bool yansin = durum == 1 || (durum >= 2 && (adim / 3) % 2);
    digitalWrite(LED_PINI, yansin ? LOW : HIGH);
  }
}
