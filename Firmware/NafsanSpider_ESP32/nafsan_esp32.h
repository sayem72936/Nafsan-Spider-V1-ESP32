// ============================================================================
//  NAFSAN ESP32 robots - shared core (the same file in every robot sketch)
// ============================================================================
//  Board    : ESP32 NodeMCU-32S (USB-C), 38 pins. Arduino IDE: board "ESP32 Dev Module",
//             Partition Scheme "Minimal SPIFFS (1.9MB APP with OTA/190KB SPIFFS)".
//  Servos   : PCA9685 16-channel servo board (I2C 0x40, SDA = GPIO21, SCL = GPIO22)
//               S1..S8  = PCA9685 outputs 0..7            (50 Hz, pulse in microseconds)
//               M1..M4  = PCA9685 outputs (8,9) (10,11) (12,13) (14,15) -> DRV8833 IN1/IN2 ...
//             This is exactly how the micro:bit "micro:Driver" works, so the programs and every
//             servo angle tested in the CAD fit checks mean the same thing on all three brains.
//  Phone    : 1) Bluetooth Classic serial (Android: the App Inventor app in PhoneApp/)
//             2) Wi-Fi: the robot is its own hotspot "NAFSAN-<ROBOT>-xxxx" (password nafsan123).
//                Open http://192.168.4.1 in Safari / Chrome (iPhone, iPad, Android, laptop).
//             3) USB serial monitor, 115200 baud (type the same letters)
//             Every link sends the same one-letter commands, each line ending in a newline.
//  Update   : http://192.168.4.1/update  - upload a new .bin over Wi-Fi (no cable needed)
//  Needs no extra libraries: everything here is part of the ESP32 Arduino core (3.x).
// ============================================================================
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Update.h>
#include "BluetoothSerial.h"
#include "driver/gpio.h"

#if !defined(CONFIG_BT_ENABLED) || !defined(CONFIG_BLUEDROID_ENABLED)
#error Bluetooth is off in this ESP32 build: choose the board "ESP32 Dev Module".
#endif

// ---------------- pins (the same in every NAFSAN ESP32 robot) ----------------
const int PIN_SDA = 21, PIN_SCL = 22;          // PCA9685
const int PIN_TRIG = 26, PIN_ECHO = 27;        // HC-SR04P "eyes" (3.3 V version)
const int PIN_BUZZER = 25;                     // passive buzzer (+ to GPIO25, - to GND)
const int PIN_LED = 2;                         // blue LED on the NodeMCU-32S
const int PIN_LIGHTS = 4;                      // optional lights (LED + 220 ohm to GND)
const int PIN_LINE_L = 32, PIN_LINE_C = 33, PIN_LINE_R = 34;   // optional TCRT5000 line sensors
const int PIN_EXTRA_SERVO = 13;                // a 9th servo straight on the ESP32 (Dog neck)

inline int clampi(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float smooth(float s) { return 0.5f - 0.5f * cosf(PI * s); }   // 0..1 eased (cosine)

// ============================================================================
//  PCA9685: servos S1..S8 and motor outputs M1..M4
// ============================================================================
namespace drv {
const uint8_t ADDR = 0x40;
static bool ready = false;
static bool present = false;

inline void w8(uint8_t reg, uint8_t v) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.write(v);
  Wire.endTransmission();
}

inline uint8_t r8(uint8_t reg) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom((int)ADDR, 1);
  return Wire.available() ? Wire.read() : 0;
}

/** Wake the PCA9685, 50 Hz, auto-increment on. */
inline void init() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.beginTransmission(ADDR);
  present = Wire.endTransmission() == 0;
  if (!present) Serial.println("!! PCA9685 not found: check SDA->21, SCL->22, VCC->3V3, GND");
  w8(0x00, 0x00);
  uint8_t old = r8(0x00);
  w8(0x00, (old & 0x7F) | 0x10);   // sleep
  w8(0xFE, 121);                   // prescale: 25 MHz / 4096 / 50 Hz - 1
  w8(0x00, old);
  delayMicroseconds(5000);
  w8(0x00, old | 0xA1);            // restart + auto-increment + all-call
  ready = true;
}

/** One PWM output: on at 0, off at `off` (0..4095). */
inline void pwm(int ch, int off) {
  if (!ready) init();
  off = clampi(off, 0, 4095);
  Wire.beginTransmission(ADDR);
  Wire.write(0x06 + 4 * ch);
  Wire.write(0);
  Wire.write(0);
  Wire.write(off & 0xFF);
  Wire.write((off >> 8) & 0x0F);
  Wire.endTransmission();
}

inline int usToTicks(float us) { return us <= 0 ? 0 : (int)lroundf(us * 4096.0f / 20000.0f); }

/** Servo S1..S8, pulse in microseconds (0 = signal off, the servo goes limp). */
inline void servoUs(int s, float us) { pwm(s - 1, usToTicks(us)); }

/** S1..S(n) in one I2C write. us[0] = S1 ... us[n-1] (n <= 8). */
inline void servosUs(const float* us, int n) {
  if (!ready) init();
  n = clampi(n, 0, 8);
  Wire.beginTransmission(ADDR);
  Wire.write(0x06);
  for (int s = 0; s < n; s++) {
    int v = usToTicks(us[s]);
    Wire.write(0);
    Wire.write(0);
    Wire.write(v & 0xFF);
    Wire.write((v >> 8) & 0x0F);
  }
  Wire.endTransmission();
}

/** Servo angle 0..180 deg -> pulse 544..2400 us (the same scale as the Arduino Servo library,
 *  so every angle tested in the CAD fit checks means the same thing here). */
inline float angleUs(float deg) { return 544.0f + clampf(deg, 0, 180) * 1856.0f / 180.0f; }

/** DC motor M1..M4 through a DRV8833, speed -255..255 (+ = "forward": motor red wire on OUT1/OUT3). */
inline void motor(int m, int speed) {
  speed = clampi(speed, -255, 255);
  int pp = 8 + (m - 1) * 2;        // IN1 / IN3
  int pn = pp + 1;                 // IN2 / IN4
  int v = abs(speed) * 16;
  if (speed >= 0) { pwm(pn, 0); pwm(pp, v); }
  else            { pwm(pp, 0); pwm(pn, v); }
}

inline void motorsOff() { for (int m = 1; m <= 4; m++) motor(m, 0); }
}  // namespace drv

/** A servo straight on an ESP32 pin (only the Dog's neck uses this). */
namespace pinservo {
static bool attached = false;
inline void writeUs(int pin, float us) {
  if (!attached) { ledcAttach(pin, 50, 14); attached = true; }
  ledcWrite(pin, us <= 0 ? 0 : (uint32_t)lroundf(us * 16384.0f / 20000.0f));
}
}  // namespace pinservo

// ============================================================================
//  HC-SR04P: measured in the background with an interrupt (never blocks the robot)
// ============================================================================
namespace sonar {
static volatile uint32_t riseUs = 0, widthUs = 0;
static volatile bool fresh = false;
static uint32_t lastTrig = 0;
static int lastCm = 400;
static int misses = 0;

static void IRAM_ATTR isr() {
  if (gpio_get_level((gpio_num_t)PIN_ECHO)) riseUs = micros();
  else { widthUs = micros() - riseUs; fresh = true; }
}

inline void begin() {
  pinMode(PIN_TRIG, OUTPUT);
  digitalWrite(PIN_TRIG, LOW);
  pinMode(PIN_ECHO, INPUT_PULLDOWN);
  attachInterrupt(digitalPinToInterrupt(PIN_ECHO), isr, CHANGE);
}

/** Call often: fires a ping every 60 ms and keeps the last distance. */
inline void update() {
  uint32_t now = millis();
  if (now - lastTrig < 60) return;
  if (fresh) {
    fresh = false;
    misses = 0;
    uint32_t w = widthUs;
    lastCm = (w == 0 || w > 23200) ? 400 : (int)(w / 58);
  } else if (++misses >= 2) lastCm = 400;      // no echo at all = nothing in range
  lastTrig = now;
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
}

/** Distance in cm (400 = nothing in range). */
inline int cm() { return lastCm; }
}  // namespace sonar

// ============================================================================
//  Buzzer (passive): beeps and the horn, without stopping the program
// ============================================================================
namespace sound {
static bool attached = false;
static uint32_t stopAt = 0;
static bool continuous = false;
inline void att() { if (!attached) { ledcAttach(PIN_BUZZER, 2000, 10); ledcWrite(PIN_BUZZER, 0); attached = true; } }
inline void off() { att(); ledcWriteTone(PIN_BUZZER, 0); stopAt = 0; continuous = false; }
inline void tone(int hz, int ms) { att(); ledcWriteTone(PIN_BUZZER, hz); stopAt = millis() + ms; if (!stopAt) stopAt = 1; continuous = false; }
inline void ring(int hz) { att(); ledcWriteTone(PIN_BUZZER, hz); stopAt = 0; continuous = true; }
inline void update() { if (stopAt && (int32_t)(millis() - stopAt) >= 0) off(); }
}  // namespace sound

/** Short tone without stopping the program (like the micro:bit's beep). */
inline void beep(int ms, int hz) { sound::tone(hz, ms); }
/** A short tune: waits for each note (only used at power-up). */
inline void chirps(std::initializer_list<int> hz, int ms = 90, int gap = 30) {
  for (int h : hz) { sound::tone(h, ms); delay(ms + gap); }
  sound::off();
}

// ============================================================================
//  Status LED (the ESP32 has no display: the blue LED shows what the robot is doing)
// ============================================================================
enum Face { FACE_ASLEEP, FACE_READY, FACE_AUTO, FACE_BUSY };
namespace status {
static Face face = FACE_ASLEEP;
inline void update() {
  uint32_t t = millis();
  bool on;
  switch (face) {
    case FACE_ASLEEP: on = (t % 2000) < 100; break;               // short blink: waiting for the phone
    case FACE_READY:  on = true; break;                           // steady: connected
    case FACE_AUTO:   on = (t % 1000) < 100 || ((t % 1000) > 200 && (t % 1000) < 300); break;   // double blink
    default:          on = (t % 300) < 150; break;                // fast blink: busy (dance, demo ...)
  }
  digitalWrite(PIN_LED, on);
}
}  // namespace status
inline void showFace(Face f) { status::face = f; }

// ============================================================================
//  Phone link: Bluetooth Classic + Wi-Fi web controller + USB serial
// ============================================================================
#include "app_page.h"          // the Wi-Fi controller page of this robot (made by PhoneApp/build_app.py)

namespace phone {
typedef void (*Handler)(char c);
typedef void (*LineHandler)(const String& s);

static BluetoothSerial BT;
static WebServer web(80);
static Handler handler = nullptr;
static LineHandler lineHandler = nullptr;
static const char* byeCmd = "D";
static String btName, apName;
static String btBuf, usbBuf;
static String tele = "";
static volatile bool btUp = false;
static uint32_t webLast = 0;
static bool wasConnected = false;
bool connected = false;
uint32_t lastCmd = 0;
const char* AP_PASSWORD = "nafsan123";

inline void dispatch(const String& raw) {
  String s = raw;
  s.trim();
  if (!s.length()) return;
  lastCmd = millis();
  if (lineHandler) { lineHandler(s); return; }
  for (unsigned i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c != '\r' && c != ' ' && handler) handler(c);
  }
}

inline void btEvent(esp_spp_cb_event_t ev, esp_spp_cb_param_t*) {
  if (ev == ESP_SPP_SRV_OPEN_EVT) btUp = true;
  else if (ev == ESP_SPP_CLOSE_EVT) btUp = false;
}

inline void sendCors() { web.sendHeader("Access-Control-Allow-Origin", "*"); web.sendHeader("Cache-Control", "no-store"); }

inline void webRoutes() {
  web.on("/", HTTP_GET, [] { web.send_P(200, "text/html; charset=utf-8", APP_PAGE); });
  web.on("/c", HTTP_GET, [] {            // a command: /c?k=F    reply = the robot's last telemetry line
    webLast = millis();
    if (web.hasArg("k")) dispatch(web.arg("k"));
    sendCors();
    web.send(200, "text/plain; charset=utf-8", tele);
  });
  web.on("/t", HTTP_GET, [] {            // telemetry only (the page asks every 0.4 s = "I am still here")
    webLast = millis();
    sendCors();
    web.send(200, "text/plain; charset=utf-8", tele);
  });
  web.on("/update", HTTP_GET, [] {
    web.send(200, "text/html",
             "<meta name=viewport content='width=device-width'><body style='font-family:sans-serif;padding:20px'>"
             "<h2>Update the robot program</h2><p>Choose the robot's <b>.bin</b> file (from its Firmware folder).</p>"
             "<form method=POST enctype=multipart/form-data><input type=file name=f accept=.bin><br><br>"
             "<input type=submit value=Upload style='font-size:18px'></form>");
  });
  web.on("/update", HTTP_POST, [] {
    bool ok = !Update.hasError();
    web.send(200, "text/html", ok ? "Done - the robot restarts now." : "Update FAILED - try again.");
    delay(500);
    if (ok) ESP.restart();
  }, [] {
    HTTPUpload& u = web.upload();
    if (u.status == UPLOAD_FILE_START) { drv::motorsOff(); Update.begin(UPDATE_SIZE_UNKNOWN); }
    else if (u.status == UPLOAD_FILE_WRITE) Update.write(u.buf, u.currentSize);
    else if (u.status == UPLOAD_FILE_END) Update.end(true);
  });
  web.onNotFound([] { web.sendHeader("Location", "/"); web.send(302, "text/plain", ""); });
}

/** Start every link. shortName: "R1", "ARM", "DOG" ...  The robot is then called
 *  "NAFSAN-<shortName>-xxxx" (xxxx = the end of its own chip number, so a class full of
 *  robots never mixes them up) on Bluetooth and on Wi-Fi. */
inline void start(const char* shortName, Handler h, LineHandler lh = nullptr, const char* bye = "D") {
  handler = h;
  lineHandler = lh;
  byeCmd = bye;
  uint64_t mac = ESP.getEfuseMac();
  char id[8];
  snprintf(id, sizeof id, "%02X%02X", (unsigned)((mac >> 32) & 0xFF), (unsigned)((mac >> 40) & 0xFF));
  btName = String("NAFSAN-") + shortName + "-" + id;
  apName = btName;
  BT.register_callback(btEvent);
  BT.begin(btName);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(apName.c_str(), AP_PASSWORD);
  webRoutes();
  web.begin();
  Serial.println();
  Serial.println("Bluetooth name : " + btName);
  Serial.println("Wi-Fi hotspot  : " + apName + "   password: " + AP_PASSWORD);
  Serial.println("Web controller : http://192.168.4.1");
}

/** Send one line to every phone (telemetry, e.g. "Eyes 23 cm"). */
inline void send(const String& s) {
  tele = s;
  if (btUp) BT.print(s + "\n");
}

/** Call in loop(): reads the phone / USB, serves the web page, notices a lost link. */
inline void poll() {
  while (BT.available()) {
    char c = BT.read();
    if (c == '\n') { dispatch(btBuf); btBuf = ""; }
    else if (btBuf.length() < 64) btBuf += c;
  }
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { dispatch(usbBuf); usbBuf = ""; }
    else if (usbBuf.length() < 64) usbBuf += c;
  }
  web.handleClient();
  connected = btUp || (webLast && millis() - webLast < 2500);
  if (connected != wasConnected) {
    wasConnected = connected;
    if (!connected) {                    // link lost: stop everything
      btBuf = "";
      if (lineHandler) lineHandler(byeCmd);
      else if (handler) for (const char* p = byeCmd; *p; p++) handler(*p);
    }
  }
}
}  // namespace phone

/** Everything in the background, in one call at the top of loop(). */
inline void nafsanPoll() {
  phone::poll();
  sonar::update();
  sound::update();
  status::update();
}

/** Start the hardware (call first in setup()). */
inline void nafsanBegin() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_LIGHTS, OUTPUT);
  digitalWrite(PIN_LIGHTS, LOW);
  sonar::begin();
  sound::off();
  drv::init();
}

/** delay() that keeps the links, sonar and buzzer running. */
inline void wait(uint32_t ms) {
  uint32_t t0 = millis();
  while (millis() - t0 < ms) { nafsanPoll(); delay(2); }
}
