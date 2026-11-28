#include "ArduinoGraphics.h"
#include "Arduino_LED_Matrix.h"
// #include <EEPROM.h>

ArduinoLEDMatrix matrix;

// Secret key harus SAMA PERSIS dengan yang ada di index.html
const String SECRET_KEY = "HACKATHON-2026-SECURE";
// const int EEPROM_ADDR = 0;

uint32_t counter = 1;
String currentOTP = "------";

// Fungsi Hash FNV-1a 32-bit (identik dengan versi JavaScript)
uint32_t fnv1aHash(String data) {
  uint32_t hash = 2166136261UL;
  for (unsigned int i = 0; i < data.length(); i++) {
    hash ^= (uint8_t)data[i];
    hash *= 16777619UL;
  }
  return hash;
}

void showOnMatrix(String text) {
  matrix.beginDraw();
  matrix.stroke(0xFFFFFFFF);
  matrix.textScrollSpeed(75);

  String displayMsg = "   " + text + "   ";
  matrix.textFont(Font_5x7);
  matrix.beginText(0, 1, 0xFFFFFF);
  matrix.println(displayMsg);
  matrix.endText(SCROLL_LEFT);
  matrix.endDraw();
}

void generateOTP() {
  String payload = SECRET_KEY + ":" + String(counter);
  uint32_t hash = fnv1aHash(payload);
  uint32_t otp = hash % 1000000UL;

  char otpStr[7];
  sprintf(otpStr, "%06lu", otp);
  currentOTP = String(otpStr);

  Serial.println("==============================");
  Serial.print("Counter : #");
  Serial.println(counter);
  Serial.print("OTP CODE: ");
  Serial.println(currentOTP);
  Serial.println("==============================");

  counter++;
  // EEPROM.put(EEPROM_ADDR, counter);

  showOnMatrix(currentOTP);
  delay(300);
  showOnMatrix(currentOTP);
}

void setup() {
  Serial.begin(9600);
  matrix.begin();

  // EEPROM.get(EEPROM_ADDR, counter);
  // if (counter == 0 || counter == 0xFFFFFFFF) {
  //   counter = 1;
  //   EEPROM.put(EEPROM_ADDR, counter);
  // }

  showOnMatrix("UNOKEY");

  Serial.println("\n=== UNOKEY: ISOLATED AUTHENTICATOR READY ===");
  Serial.println("Perintah: G (Generate OTP) | R (Ulangi) | RESET (Reset ke #1)");
}

void loop() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    cmd.toUpperCase();

    if (cmd == "RESET") {
      counter = 1;
      // EEPROM.put(EEPROM_ADDR, counter);
      currentOTP = "------";
      Serial.println(">> Counter di-reset ke #1.");
      showOnMatrix("RST");
    } else if (cmd == "R") {
      Serial.println(">> Ulangi OTP: " + currentOTP);
      showOnMatrix(currentOTP);
    } else if (cmd == "G" || cmd.length() > 0) {
      generateOTP();
    }
  }
}