// ============================================================================
//  NAFSAN SPIDER V1 - ESP32 edition: 4-legged walking robot, Bluetooth / Wi-Fi
// ============================================================================
//  Hardware : ESP32 NodeMCU-32S (USB-C) + PCA9685 servo board
//             8 x SG90 servos on PCA9685 outputs 0..7 = S1..S8:
//                S1 FL hip  S2 FL knee  S3 FR hip  S4 FR knee
//                S5 RL hip  S6 RL knee  S7 RR hip  S8 RR knee
//             HC-SR04P eyes: TRIG -> GPIO26, ECHO -> GPIO27, VCC -> 3V3
//             passive buzzer on GPIO25
//             2 x 18650 -> switch -> 5 V 3 A buck -> PCA9685 V+ and ESP32 5V
//  Phone app: Android: PhoneApp/NafsanSpider_Android.aia (App Inventor, Bluetooth)
//             iPhone : join Wi-Fi "NAFSAN-SPIDER-xxxx" (password nafsan123), open http://192.168.4.1
//  Arduino IDE: board "ESP32 Dev Module", Partition Scheme "Minimal SPIFFS (1.9MB APP with OTA)"
//
//  Commands:  F forward  B back  L turn left  R turn right  S stop
//             G fwd-left  I fwd-right  H back-left  J back-right   Y crab left  T crab right
//             0..9 speed (slow..fast)  q fastest
//             U / u body higher / lower   K trot gait   k creep gait
//             P stand  O rest  C calibrate (every servo to 90 deg)
//             W wave  E dance  Z push-ups   A auto obstacle-avoid  M manual
//             V / v horn on / off   D stop everything   # app hello (failsafe + telemetry)
// ============================================================================
#include "nafsan_esp32.h"

// ---------------- calibration ----------------
// fine trim in degrees, after the horns are fitted in calibrate pose (see the guide)
const float TRIM[8] = {0, 0, 0, 0, 0, 0, 0, 0};
// a servo turns the wrong way? flip its 1 to -1
const float DIR[8] = {1, 1, 1, 1, 1, 1, 1, 1};

// ---------------- geometry (matches the 3D model, do not change) ----------------
const float FWD[4] = {-1, 1, -1, 1};      // FL FR RL RR: hip sign that moves the foot forward
const float SIDE[4] = {1, 1, -1, -1};     // hip sign that moves the foot to the left
const float HIP_MIN = -40, HIP_MAX = 40;  // tested collision-free range (CAD/check_fit.py)
const float KNEE_MIN = -40, KNEE_MAX = 35;

// ---------------- tuning ----------------
const float STRIDE = 18, TURN = 16, LIFT = 28;
const float HEIGHT_MIN = -15, HEIGHT_MAX = 25;
const float MAX_STEP = 6.0;               // deg per 20 ms tick outside the gait
const uint32_t TICK_MS = 20;
const uint32_t FAILSAFE_MS = 700;
const int AVOID_CM = 20;

// ---------------- state ----------------
float cur[8] = {0}, tgt[8] = {0};
float height = 0;
int speedLevel = 7;
bool trot = true;
float vx = 0, vy = 0, wz = 0;
float phase = 0;
bool walking = false;
bool autoMode = false;
bool smartApp = false;
bool calibrating = false;
int avoidStep = 0;
uint32_t avoidUntil = 0;
bool horn = false;

// key-frame actions: 8 joint angles + time in 10 ms units
typedef float Frame[9];
const Frame WAVE[] = {
    {0, 15, 0, 0, 0, 0, 0, -15, 40}, {25, -40, 0, 0, 0, 0, 0, -15, 40}, {-15, -40, 0, 0, 0, 0, 0, -15, 30},
    {25, -40, 0, 0, 0, 0, 0, -15, 30}, {-15, -40, 0, 0, 0, 0, 0, -15, 30}, {25, -40, 0, 0, 0, 0, 0, -15, 30},
    {0, 15, 0, 0, 0, 0, 0, -15, 40}, {0, 0, 0, 0, 0, 0, 0, 0, 40}};
const Frame DANCE[] = {
    {20, 15, 20, -15, 20, -15, 20, 15, 30}, {-20, -15, -20, 15, -20, 15, -20, -15, 30},
    {20, 15, 20, -15, 20, -15, 20, 15, 30}, {-20, -15, -20, 15, -20, 15, -20, -15, 30},
    {0, 25, 0, 25, 0, -20, 0, -20, 30}, {0, -20, 0, -20, 0, 25, 0, 25, 30},
    {0, 25, 0, 25, 0, -20, 0, -20, 30}, {0, -20, 0, -20, 0, 25, 0, 25, 30},
    {30, 0, -30, 0, -30, 0, 30, 0, 35}, {-30, 0, 30, 0, 30, 0, -30, 0, 35}, {0, 0, 0, 0, 0, 0, 0, 0, 40}};
const Frame PUSHUPS[] = {
    {0, 30, 0, 30, 0, 30, 0, 30, 40}, {0, -25, 0, -25, 0, -25, 0, -25, 50}, {0, 30, 0, 30, 0, 30, 0, 30, 50},
    {0, -25, 0, -25, 0, -25, 0, -25, 50}, {0, 30, 0, 30, 0, 30, 0, 30, 50}, {0, 0, 0, 0, 0, 0, 0, 0, 40}};
const Frame* action = nullptr;
int actionLen = 0, actionIdx = 0;
uint32_t frameStart = 0;
float frameFrom[8];

float clampJoint(int i, float a) { return i % 2 == 0 ? clampf(a, HIP_MIN, HIP_MAX) : clampf(a, KNEE_MIN, KNEE_MAX); }

void writeServos() {
  float us[8];
  for (int i = 0; i < 8; i++) us[i] = drv::angleUs(90 + DIR[i] * clampJoint(i, cur[i]) + TRIM[i]);
  drv::servosUs(us, 8);
}

void standPose(float* p) {
  for (int l = 0; l < 4; l++) {
    p[2 * l] = 0;
    p[2 * l + 1] = height;
  }
}

template <size_t N> void startAction(const Frame (&a)[N]) {
  walking = false;
  vx = vy = wz = 0;
  calibrating = false;
  action = a;
  actionLen = N;
  actionIdx = 0;
  frameStart = millis();
  for (int i = 0; i < 8; i++) frameFrom[i] = cur[i];
}

void stopAll() {
  action = nullptr;
  walking = false;
  vx = vy = wz = 0;
  calibrating = false;
  standPose(tgt);
}

void drive(float x, float y, float w) {
  action = nullptr;
  calibrating = false;
  vx = x;
  vy = y;
  wz = w;
  if (!walking) {
    walking = true;
    phase = 0;
  }
}

const float OFF_T[4] = {0.0, 0.5, 0.5, 0.0};
const float OFF_C[4] = {0.0, 0.5, 0.75, 0.25};

void gaitPose(float dt) {
  float period = 1500 - 100 * speedLevel;
  if (!trot) period *= 1.6;
  phase += dt / period;
  if (phase >= 1) phase -= 1;
  float duty = trot ? 0.5 : 0.75;
  for (int l = 0; l < 4; l++) {
    float a = clampf(STRIDE * (vx * FWD[l] + vy * SIDE[l]) + TURN * wz, HIP_MIN * 0.95, HIP_MAX * 0.95);
    float p = phase - (trot ? OFF_T[l] : OFF_C[l]);
    if (p < 0) p += 1;
    float hip = 0, knee = height;
    if (p < 1 - duty) {
      float s = p / (1 - duty);
      hip = -a + 2 * a * smooth(s);
      knee = height - LIFT * sinf(PI * s);
    } else {
      float s = (p - (1 - duty)) / duty;
      hip = a - 2 * a * s;
    }
    cur[2 * l] = hip;
    cur[2 * l + 1] = knee;
  }
}

void handle(char c) {
  if (c >= '0' && c <= '9') {
    speedLevel = c - '0' + 1;
    return;
  }
  if (c == 'F') drive(1, 0, 0);
  else if (c == 'B') drive(-1, 0, 0);
  else if (c == 'L') drive(0, 0, 1);
  else if (c == 'R') drive(0, 0, -1);
  else if (c == 'G') drive(1, 0, 0.6);
  else if (c == 'I') drive(1, 0, -0.6);
  else if (c == 'H') drive(-1, 0, -0.6);
  else if (c == 'J') drive(-1, 0, 0.6);
  else if (c == 'Y') drive(0, 1, 0);
  else if (c == 'T') drive(0, -1, 0);
  else if (c == 'S') {
    if (!autoMode) {
      walking = false;
      vx = vy = wz = 0;
      standPose(tgt);
    }
  } else if (c == 'q') speedLevel = 10;
  else if (c == 'U') { height = min(height + 5, HEIGHT_MAX); if (!walking && !action) standPose(tgt); }
  else if (c == 'u') { height = max(height - 5, HEIGHT_MIN); if (!walking && !action) standPose(tgt); }
  else if (c == 'K') trot = true;
  else if (c == 'k') trot = false;
  else if (c == 'P') stopAll();
  else if (c == 'O') { stopAll(); for (int l = 0; l < 4; l++) tgt[2 * l + 1] = KNEE_MIN + 10; }
  else if (c == 'C') { stopAll(); height = 0; standPose(tgt); calibrating = true; }
  else if (c == 'W') startAction(WAVE);
  else if (c == 'E') startAction(DANCE);
  else if (c == 'Z') startAction(PUSHUPS);
  else if (c == 'A') { autoMode = true; avoidStep = 0; beep(80, 2200); }
  else if (c == 'M') { autoMode = false; stopAll(); }
  else if (c == 'V') { horn = true; sound::ring(1800); }
  else if (c == 'v') { horn = false; sound::off(); }
  else if (c == 'D') { autoMode = false; stopAll(); horn = false; sound::off(); }
  else if (c == '#') { smartApp = true; beep(60, 2600); }
}

void autoAvoid() {
  uint32_t now = millis();
  int distCm = sonar::cm();
  if (avoidStep == 0) {
    if (distCm > 0 && distCm < AVOID_CM) {
      beep(120, 1500);
      drive(-1, 0, 0);
      avoidStep = 1;
      avoidUntil = now + 1500;
    } else drive(1, 0, 0);
  } else if (avoidStep == 1) {
    if (now > avoidUntil) {
      drive(0, 0, random(2) ? 1 : -1);
      avoidStep = 2;
      avoidUntil = now + 2200;
    }
  } else if (now > avoidUntil) avoidStep = 0;
}

// ---------------- status LED (the ESP32 has no display) ----------------
void face() {
  if (calibrating || action || walking) showFace(FACE_BUSY);
  else if (autoMode) showFace(FACE_AUTO);
  else if (phone::connected) showFace(FACE_READY);
  else showFace(FACE_ASLEEP);
}

// ---------------- start ----------------
void setup() {
  nafsanBegin();
  standPose(cur);
  standPose(tgt);
  for (int i = 0; i < 8; i++) {                // one servo at a time: gentle on the battery
    drv::servoUs(i + 1, drv::angleUs(90 + DIR[i] * cur[i] + TRIM[i]));
    delay(120);
  }
  phone::start("SPIDER", handle);
  chirps({2200, 2800}, 70, 50);
}

// 50 Hz motion loop; ultrasonic, auto mode and telemetry 10 x per second
void loop() {
  nafsanPoll();
  static uint32_t lastTick = millis(), lastSlow = 0;
  static int n = 0;
  uint32_t now = millis();
  if (now - lastSlow >= 100) {
    lastSlow = now;
    if (autoMode && !action) autoAvoid();
    int distCm = sonar::cm();
    if (smartApp && ++n % 5 == 0) phone::send(String("Eyes ") + (distCm >= 400 ? String("--") : String(distCm)) + " cm");
    if (!phone::connected) smartApp = false;
  }
  float dt = now - lastTick;
  if (dt < TICK_MS) return;
  if (dt > 100) dt = TICK_MS;
  lastTick = now;
  if (smartApp && !autoMode && walking && now - phone::lastCmd > FAILSAFE_MS) {
    walking = false;
    vx = vy = wz = 0;
    standPose(tgt);
  }
  if (action) {
    const Frame& f = action[actionIdx];
    float s = (now - frameStart) / (f[8] * 10);
    if (s >= 1) s = 1;
    for (int i = 0; i < 8; i++) {
      float goal = f[i] + (i % 2 == 1 ? height : 0);
      cur[i] = frameFrom[i] + (goal - frameFrom[i]) * smooth(s);
    }
    if (s >= 1) {
      for (int i = 0; i < 8; i++) frameFrom[i] = cur[i];
      frameStart = now;
      actionIdx++;
      if (actionIdx >= actionLen) {
        action = nullptr;
        standPose(tgt);
      }
    }
  } else if (walking) {
    gaitPose(dt);
  } else {
    for (int i = 0; i < 8; i++) cur[i] += clampf(tgt[i] - cur[i], -MAX_STEP, MAX_STEP);
  }
  if (calibrating) for (int i = 0; i < 8; i++) cur[i] = 0;
  writeServos();
  face();
}
