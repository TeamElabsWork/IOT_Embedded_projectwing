/*
 * Autonomous Line Following Robot - ESP32 + QTR-8A + L298N
 * Ported from the Arduino Mega/Uno version (QTRSensors + L298NX2 libraries).
 *
 * No external libraries needed: sensor calibration, line-position
 * calculation and motor PWM are implemented here (ESP32 core 2.x and 3.x).
 *
 * Board: "ESP32 Dev Module" (ESP32-WROOM-32, 30/38 pin DevKit)
 */

#include <Arduino.h>

// ---------------- Tuning ----------------
#define Kp          0.018f
#define Kd          0.0001f
#define MaxSpeed    180      // 0-255
#define BaseSpeed   150
#define SpeedTurn   150      // spin speed used for calibration + pivot turns
#define CENTER      3500     // 8 sensors -> position range 0..7000
#define LEFT_LIMIT  2900     // below this  -> pivot right
#define RIGHT_LIMIT 3800     // above this  -> pivot left
#define LINE_IS_BLACK true   // false for white line on black floor

// ---------------- Pins ----------------
// QTR-8A outputs. GPIO 36,39,34,35,32,33 = ADC1, 25,26 = ADC2.
// ADC2 is fine here because Wi-Fi is NOT used. (Don't add Wi-Fi without moving these.)
const uint8_t SensorCount = 8;
const uint8_t sensorPins[SensorCount] = {36, 39, 34, 35, 32, 33, 25, 26};

// L298N  (Motor A = RIGHT, Motor B = LEFT, same as original code)
#define ENA 16
#define IN1 17
#define IN2 18
#define ENB 19
#define IN3 21
#define IN4 22

#define LED_PIN 2            // on-board LED

// ---------------- PWM ----------------
#define PWM_FREQ 20000       // 20 kHz, silent
#define PWM_BITS 8           // 0-255 like Arduino analogWrite

#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  inline void pwmBegin() { ledcAttach(ENA, PWM_FREQ, PWM_BITS); ledcAttach(ENB, PWM_FREQ, PWM_BITS); }
  inline void pwmWrite(uint8_t pin, uint8_t duty) { ledcWrite(pin, duty); }
#else
  inline void pwmBegin() {
    ledcSetup(0, PWM_FREQ, PWM_BITS); ledcAttachPin(ENA, 0);
    ledcSetup(1, PWM_FREQ, PWM_BITS); ledcAttachPin(ENB, 1);
  }
  inline void pwmWrite(uint8_t pin, uint8_t duty) { ledcWrite(pin == ENA ? 0 : 1, duty); }
#endif

// ---------------- Motors ----------------
void motorA(int speed, bool forward) {          // right motor
  digitalWrite(IN1, forward ? HIGH : LOW);
  digitalWrite(IN2, forward ? LOW  : HIGH);
  pwmWrite(ENA, constrain(speed, 0, 255));
}
void motorB(int speed, bool forward) {          // left motor
  digitalWrite(IN3, forward ? HIGH : LOW);
  digitalWrite(IN4, forward ? LOW  : HIGH);
  pwmWrite(ENB, constrain(speed, 0, 255));
}
void stopMotors() { pwmWrite(ENA, 0); pwmWrite(ENB, 0); }

// ---------------- QTR sensor handling ----------------
uint16_t rawVal[SensorCount];
uint16_t calMin[SensorCount];
uint16_t calMax[SensorCount];
uint16_t sensorValues[SensorCount];             // calibrated 0..1000
uint16_t lastPosition = (SensorCount - 1) * 1000 / 2;

void readRaw() {
  for (uint8_t i = 0; i < SensorCount; i++) {
    rawVal[i] = analogRead(sensorPins[i]);      // 0..4095
  }
}

void calibrateStep() {
  readRaw();
  for (uint8_t i = 0; i < SensorCount; i++) {
    if (rawVal[i] < calMin[i]) calMin[i] = rawVal[i];
    if (rawVal[i] > calMax[i]) calMax[i] = rawVal[i];
  }
}

// Returns 0..7000 (0 = line under sensor 1, 7000 = under sensor 8)
uint16_t readLine() {
  readRaw();
  uint32_t weighted = 0, sum = 0;
  bool onLine = false;

  for (uint8_t i = 0; i < SensorCount; i++) {
    int32_t range = (int32_t)calMax[i] - calMin[i];
    int32_t v = 0;
    if (range > 0) v = ((int32_t)rawVal[i] - calMin[i]) * 1000 / range;
    v = constrain(v, 0, 1000);
    if (!LINE_IS_BLACK) v = 1000 - v;           // QTR-8A: dark surface -> high reading
    sensorValues[i] = v;

    if (v > 200) onLine = true;
    if (v > 50) { weighted += (uint32_t)v * i * 1000; sum += v; }
  }

  if (!onLine) {                                // line lost: saturate to last side seen
    lastPosition = (lastPosition < (SensorCount - 1) * 1000 / 2) ? 0 : (SensorCount - 1) * 1000;
  } else {
    lastPosition = weighted / sum;
  }
  return lastPosition;
}

// ---------------- Setup ----------------
int lastError = 0;

void setup() {
  Serial.begin(115200);

  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);               // full 0-3.3 V range

  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  pinMode(ENA, OUTPUT); pinMode(ENB, OUTPUT);
  pinMode(LED_PIN, OUTPUT);
  pwmBegin();
  stopMotors();

  for (uint8_t i = 0; i < SensorCount; i++) { calMin[i] = 4095; calMax[i] = 0; }

  delay(500);
  digitalWrite(LED_PIN, HIGH);                  // LED ON = calibrating
  delay(3000);                                  // place robot over the line

  // Spin in place for ~8 s so every sensor sees both line and floor
  for (int i = 0; i < 400; i++) {
    motorA(SpeedTurn, true);
    motorB(SpeedTurn, false);
    calibrateStep();
    delay(20);
  }
  stopMotors();

  digitalWrite(LED_PIN, LOW);
  delay(3000);                                  // put robot at start position
}

// ---------------- Main loop ----------------
void loop() {
  uint16_t position = readLine();

  for (uint8_t i = 0; i < SensorCount; i++) { Serial.print(sensorValues[i]); Serial.print('\t'); }
  Serial.println(position);

  // Line far to one side -> pivot in place
  if (position > RIGHT_LIMIT) {                 // robot goes left
    motorA(BaseSpeed, true);
    motorB(BaseSpeed, false);
    return;
  }
  if (position < LEFT_LIMIT) {                  // robot goes right
    motorA(BaseSpeed, false);
    motorB(BaseSpeed, true);
    return;
  }

  // PD control
  int error = (int)position - CENTER;
  int correction = Kp * error + Kd * (error - lastError);
  lastError = error;

  int rightSpeed = constrain(BaseSpeed + correction, 0, MaxSpeed);
  int leftSpeed  = constrain(BaseSpeed - correction, 0, MaxSpeed);

  motorA(rightSpeed, true);
  motorB(leftSpeed,  true);
}
