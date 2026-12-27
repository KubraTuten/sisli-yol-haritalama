/*
  BAĞLANTI TESTİ, ESP-12 (ESP8266) sürümü - montajdan sonra ilk bu kod yüklenir.
  NodeMCU ve Wemos D1 mini içindir. Hatasız derlendi, gerçek kartta DENENMEDİ.
  Arduino IDE > Araçlar > Seri Port Ekranı, hız 115200. Açılışta birkaç anlamsız harf normaldir.
  Kızılötesi: elinizi yaklaştırınca ENGEL VAR, çekince yol acik yazmalı. Yazmıyorsa karttaki
  ayar vidasını çevirin. Yüzde, son ölçümlerin kaçında engel görüldüğüdür.
  HC-SR04: elinizi yaklaştırınca SAG sayısı küçülmeli.
  Pin numaraları sisli_yol_esp12.ino ile aynıdır.
*/
#include <Arduino.h>
#include <Wire.h>

const bool KIZILOTESI_VAR = true;        // önde kızılötesi sensör var mı
const int KIZILOTESI_PINI = 13;          // kartta D7. Sensörün VCC ucu 3V3'e bağlanır, 5V'a değil
const int SENSOR_SAYISI = 1;             // HC-SR04: 0 yok, 1 var
const int TETIK_PINI = 14;               // kartta D5, TRIG
const int YANKI_PINI = 12;               // kartta D6, ECHO. DİKKAT: gerilim bölücü olmalı
const int SDA_PINI = 4;                  // kartta D2
const int SCL_PINI = 5;                  // kartta D1

int mpuAra() {
  const int adaylar[] = {0x68, 0x69};
  for (int a : adaylar) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) return a;
  }
  return 0;
}

float donmeOku(int adres) {
  Wire.beginTransmission(adres);
  Wire.write(0x6B);
  Wire.write(0x01);
  Wire.endTransmission();
  Wire.beginTransmission(adres);
  Wire.write(0x47);
  Wire.endTransmission(false);
  if (Wire.requestFrom(adres, 2) != 2) return 0;
  int yuksek = Wire.read();
  int dusuk = Wire.read();
  return (int16_t)((yuksek << 8) | dusuk) / 131.0f;
}

void setup() {
  Serial.begin(115200);
  if (SENSOR_SAYISI == 1) {
    pinMode(TETIK_PINI, OUTPUT);
    digitalWrite(TETIK_PINI, LOW);
    pinMode(YANKI_PINI, INPUT);
  }
  if (KIZILOTESI_VAR) pinMode(KIZILOTESI_PINI, INPUT);
  Wire.begin(SDA_PINI, SCL_PINI);
  Serial.println("\nBaglanti testi basladi");
}

void loop() {
  if (KIZILOTESI_VAR) {
    int engel = 0;
    for (int i = 0; i < 100; i++) {
      if (digitalRead(KIZILOTESI_PINI) == LOW) engel++;
      delay(1);
    }
    Serial.printf("KIZILOTESI: %s (%%%d)   ", engel >= 25 ? "ENGEL VAR" : "yol acik ", engel);
  }
  if (SENSOR_SAYISI == 1) {
    digitalWrite(TETIK_PINI, HIGH);
    delayMicroseconds(12);
    digitalWrite(TETIK_PINI, LOW);
    unsigned long sure = pulseIn(YANKI_PINI, HIGH, 30000);
    if (sure == 0) Serial.print("SAG: yanki yok   ");
    else           Serial.printf("SAG: %5.1f cm   ", sure * 0.0343f / 2);
    delay(60);
  }
  int adres = mpuAra();
  if (adres == 0) Serial.println("| JIROSKOP YOK");
  else            Serial.printf("| donme: %6.1f derece/saniye\n", donmeOku(adres));
  delay(200);
}
