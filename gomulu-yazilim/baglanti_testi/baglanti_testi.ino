/*
  BAĞLANTI TESTİ - montajdan sonra ilk bu kod yüklenir.
  Arduino IDE > Araçlar > Seri Port Ekranı, hız 115200.
  Her takılı sensörün önüne elinizi koyun; yalnızca o sensörün sayısı değişmeli.
  Kızılötesi: elinizi yaklaştırınca ENGEL VAR, çekince yol acik yazmalı. Yazmıyorsa karttaki
  ayar vidasını çevirin. Yüzde, son ölçümlerin kaçında engel görüldüğüdür.
  Henüz takılmamış sensörün satırı anlamsızdır, ona bakmayın.
  Pin numaraları sisli_yol.ino ile aynıdır.
*/
#include <Arduino.h>
#include <Wire.h>

const bool KIZILOTESI_VAR = true;        // önde kızılötesi sensör var mı
const int KIZILOTESI_PINI = 33;          // OUT (S) ucu. Sensörün VCC (+) ucu 3V3'e bağlanır, 5V'a değil
const int SENSOR_SAYISI = 3;             // HC-SR04 sayısı. 0: yok, 1: yalnızca sağda (26 ve 35), 2: ön ve sağ, 3: ön, sağ, sol
const char* AD[]       = {"ON", "SAG", "SOL"};
const int TETIK_PINI[] = {25, 26, 27};
const int YANKI_PINI[] = {34, 35, 32};   // DİKKAT: yankı hattında gerilim bölücü olmalı

bool takili(int i) {
  return SENSOR_SAYISI == 1 ? i == 1 : i < SENSOR_SAYISI;
}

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
  for (int i = 0; i < 3; i++) {
    if (!takili(i)) continue;
    pinMode(TETIK_PINI[i], OUTPUT);
    digitalWrite(TETIK_PINI[i], LOW);
    pinMode(YANKI_PINI[i], INPUT);
  }
  if (KIZILOTESI_VAR) pinMode(KIZILOTESI_PINI, INPUT);
  Wire.begin(21, 22);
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
  for (int i = 0; i < 3; i++) {
    if (!takili(i)) continue;
    digitalWrite(TETIK_PINI[i], HIGH);
    delayMicroseconds(12);
    digitalWrite(TETIK_PINI[i], LOW);
    unsigned long sure = pulseIn(YANKI_PINI[i], HIGH, 30000);
    if (sure == 0) Serial.printf("%s: yanki yok   ", AD[i]);
    else           Serial.printf("%s: %5.1f cm   ", AD[i], sure * 0.0343f / 2);
    delay(60);
  }
  int adres = mpuAra();
  if (adres == 0) Serial.println("| JIROSKOP YOK");
  else            Serial.printf("| donme: %6.1f derece/saniye\n", donmeOku(adres));
  delay(200);
}
