# Autonomous Line Following Robot - ESP32 + QTR-8A

PD line follower using a Pololu QTR-8A reflectance array, an L298N motor driver and an ESP32 DevKit.
Ported from the Arduino version (QTRSensors + L298NX2). **No external libraries required.**

![Wiring](Schematics/ESP32-line-follower-wiring.png)

## Pin map

| Function | ESP32 GPIO | Connects to |
|---|---|---|
| QTR sensor 1-8 | 36, 39, 34, 35, 32, 33, 25, 26 | QTR OUT1..OUT8 |
| Motor A (right) PWM / dir | 16 / 17, 18 | L298N ENA / IN1, IN2 |
| Motor B (left) PWM / dir | 19 / 21, 22 | L298N ENB / IN3, IN4 |
| Status LED | 2 | on-board LED |
| QTR VCC | 3V3 | QTR VCC |
| ESP32 VIN | - | L298N 5V out |
| GND | GND | all grounds common |

## Power
- 7.4 V (2S Li-ion) or 6xAA -> switch -> L298N 12V terminal. Keep the L298N 5V-enable jumper **on**.
- L298N 5V output -> ESP32 VIN. Never connect USB and VIN 5V at the same time without a diode.
- Remove the ENA/ENB jumpers (PWM comes from the ESP32).
- Power the QTR from **3V3** so sensor outputs stay <= 3.3 V (ESP32 ADC limit).

## Changes from the Arduino version
- 10-bit -> 12-bit ADC; sensors calibrated and normalised to 0-1000 in code, position range still 0-7000, so Kp/Kd/thresholds carry over.
- `L298NX2` replaced by LEDC PWM at 20 kHz (works on ESP32 core 2.x and 3.x).
- Serial baud 115200.
- Sensors 7 and 8 use ADC2 (GPIO25/26). This is fine without Wi-Fi/Bluetooth; if you add Wi-Fi, move them to ADC1 pins.
- GPIO 16/17 are used by PSRAM on WROVER modules - use other pins if you have a WROVER.
- `LINE_IS_BLACK` flag for white-on-black tracks.

## Usage
1. Board: **ESP32 Dev Module**, open `firmware/LFR-ESP32-QTR.ino`, upload.
2. Power on. LED on = place the robot over the line; it spins ~8 s to calibrate.
3. LED off = 3 s to place it at the start, then it runs.
4. Open Serial Monitor (115200) to see sensor values and position. Tune `Kp`, `Kd`, `BaseSpeed`.
5. If it turns the wrong way, swap the motor wires (or IN pins) on the L298N.

Tuning guide: http://robotresearchlab.com/2019/02/16/pid-line-follower-tuning/
