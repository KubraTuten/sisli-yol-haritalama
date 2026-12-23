/*
  BAĞLANTI TESTİ - montajdan sonra ilk bu kod yüklenir.
  Arduino IDE > Araçlar > Seri Port Ekranı, hız 115200.
  Her sensörün önüne elinizi koyun; yalnızca o sensörün sayısı değişmeli.
  Pin numaraları sisli_yol.ino ile aynıdır.
*/
#include <Arduino.h>
#include <Wire.h>

const char* AD[]       = {"ON", "SAG", "SOL"};
const int TETIK_PINI[] = {25, 26, 27};
const int YANKI_PINI[] = {34, 35, 32};   // DİKKAT: yankı hattında gerilim bölücü olmalı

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
    pinMode(TETIK_PINI[i], OUTPUT);
    digitalWrite(TETIK_PINI[i], LOW);
    pinMode(YANKI_PINI[i], INPUT);
  }
  Wire.begin(21, 22);
  Serial.println("\nBaglanti testi basladi");
}

void loop() {
  for (int i = 0; i < 3; i++) {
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
