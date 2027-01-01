# Sand Rover — ESP32 Bluetooth-Controlled 4WD Rover

**ELabs | IoT & Embedded Systems Domain**  
KIIT Deemed to be University, Bhubaneswar

[← Back to Sand Rover overview](../README.md) | [FlySky / ESC alternative](../flysky/README.md)

## Overview

This implementation uses an ESP32, a smartphone running Dabble and two
independent brushed DC motor-driver channels to control the Sand Rover.
The previously described ELabs rover uses four 500 RPM Johnson geared DC
motors, two connected in parallel on each side.

The ESP32 receives Bluetooth Low Energy (BLE) Gamepad commands and
generates the PWM and direction signals used to drive the vehicle. The
original supplied Arduino sketch is included in this folder.

For the competition specifications, mechanical design, common components,
motor-pair wiring and power considerations, see the
[main Sand Rover README](../README.md).

## Implementation-specific hardware

The [common hardware list](../README.md#general-components) describes the
chassis, four motors, wheels, battery, mounting hardware and payload carrier.
For this control method, add:

| Component | Qty | Purpose |
| --- | ---: | --- |
| ESP32 development board | 1 | Receives BLE commands and generates control signals |
| Dual-channel brushed DC H-bridge or two independent motor drivers | 2 channels | One PWM/enable and two direction inputs per side |
| Regulated supply for ESP32 | 1 | Stable power for the board |
| Smartphone with Dabble | 1 | Wireless digital Gamepad |

The original motor rating is 500 RPM. Exact motor voltage/current, driver
model, battery specifications and chassis dimensions were not supplied.
Choose a driver and power system using the actual hardware specifications;
see [motor and power sizing](../README.md#motor-driver-and-power-selection).

## System architecture

```mermaid
flowchart TD
    A["Smartphone — Dabble Gamepad"] -->|"Bluetooth LE"| B["ESP32"]
    B -->|"PWM + 2 direction inputs"| C["Left driver channel"]
    B -->|"PWM + 2 direction inputs"| D["Right driver channel"]
    C --> E["Left front motor"]
    C --> F["Left rear motor"]
    D --> G["Right front motor"]
    D --> H["Right rear motor"]
    P["Protected battery supply"] --> C
    P --> D
    P --> Q["Suitable regulated ESP32 supply"]
    Q --> B
```

## Motor and power connections

Connect the two left motors in parallel to the left driver's output pair
and the two right motors in parallel to the right driver's output pair.
See the [shared motor wiring diagram](../README.md#parallel-motor-wiring).

Connect the protected battery supply to the driver's motor-power input and
supply the ESP32 from a compatible regulated supply. For a shared-ground
driver interface, join ESP32 ground and driver signal ground according to
the driver datasheet. Keep the two motor-output channels isolated.

The controller is not a source of motor power. Check the combined motor
current on each driver channel before connecting the battery.

## ESP32 pin connections

The program assumes a motor driver with **one PWM/enable input and two
direction inputs per channel**. Map the signals below to the actual
driver's documented inputs.

| Function | Code variable | ESP32 GPIO | Driver input |
| --- | --- | ---: | --- |
| Right motor speed | `r_pwm` | 14 | Right PWM / enable |
| Left motor speed | `l_pwm` | 32 | Left PWM / enable |
| Right forward | `RF` | 27 | Right IN1 |
| Right reverse | `RB` | 26 | Right IN2 |
| Left forward | `LF` | 25 | Left IN1 |
| Left reverse | `LB` | 33 | Left IN2 |
| Logic ground | — | GND | Driver signal GND (for a shared-ground interface) |

Ensure the driver accepts ESP32's 3.3 V logic and that its supply and
enable/standby pins are configured according to its datasheet. Motor
power comes through the driver from a suitable battery, not from an ESP32
GPIO or the ESP32's 3.3 V pin. Use appropriate inductive-current protection
for the driver and a regulated controller supply. Disconnect motor power
before changing wiring.

A conventional RC ESC generally accepts servo-style control pulses instead
of separate PWM and direction inputs. This sketch is **not plug-and-play
with such an ESC**, or with driver modules requiring a different signal
interface. The receiver/driver protocol and the code must agree.

## Software requirements

- Arduino IDE
- Espressif Arduino ESP32 board package, **2.x series**
- STEMpedia DabbleESP32 Arduino library compatible with the 2.x board package
- Dabble smartphone application with BLE Gamepad support

The original sketch uses the legacy functions `ledcSetup()`,
`ledcAttachPin()` and channel-based `ledcWrite()`. These were changed in
Arduino-ESP32 3.x. Start with the 2.x core and a matching DabbleESP32 release
(e.g., the older 1.5.x series); the exact combination used on the rover was
not provided or retested. If migrating to 3.x, update the PWM calls and
use a compatible library version rather than compiling the original
unchanged.

## Getting started

1. Extract this folder and open [`esp32.ino`](esp32.ino) in Arduino IDE.
2. In Boards Manager, install a compatible version of **esp32 by Espressif
   Systems**. Select the ESP32 board model and correct USB serial port.
3. Install the **DabbleESP32** library through Library Manager or obtain a
   compatible version from the [official library repository](https://github.com/STEMpedia/DabbleESP32).
4. Keep motor power disconnected while compiling and uploading the sketch.
5. Install [Dabble](https://thestempedia.com/product/dabble/) on the phone.
6. Enable Bluetooth and grant the app the permissions required by the phone.
7. Connect within the Dabble app to the ESP32 device named
   `ESP32_RC_Car` and select the Gamepad module in Digital mode.
8. With the rover securely supported and the wheels clear of the ground,
   test the directions and stop behavior using the commissioning checklist
   below before any ground run.

## Gamepad controls

| Dabble input | Intended command |
| --- | --- |
| Up | Forward |
| Down | Reverse |
| Left | Left steering command |
| Right | Right steering command |
| Square | Stop |
| Triangle | Increase PWM setting by 10 |
| Circle | Decrease PWM setting by 10 |

The `GamePad` button checks are read through `Dabble.processInput()`.
The speed setting is limited to 0–255 and starts at 150.

### Actual output logic of the supplied code

| Button | Right direction | Right PWM | Left direction | Left PWM |
| --- | --- | --- | --- | --- |
| Up | Forward | speed | Forward | speed |
| Down | Reverse | speed | Reverse | speed |
| Left | Both inputs LOW | speed / 2 | Forward | speed |
| Right | Forward | speed | Both inputs LOW | speed / 2 |
| Square | Both inputs LOW | 0 | Both inputs LOW | 0 |

The effect of two LOW direction inputs is dependent on the motor driver.
For conventional forward-wired skid steer, driving only the left side tends
to turn the rover right; driving only the right side tends to turn it left.
The sketch's Left/Right labels may therefore be reversed relative to the
actual chassis. Verify this on the raised rover and swap steering commands
or correct side assignments if necessary.

The inactive side in the original turning logic retains a nonzero PWM
setting; it is not an independently guaranteed motor disable.

## Working principle

### 1. Bluetooth communication

The ESP32 initializes its BLE communication using the name
`ESP32_RC_Car`. The Dabble application sends the Gamepad button states,
which the firmware continually processes.

### 2. Direction control

A forward/reverse pair of digital outputs controls each motor-driver
channel. Both left wheels move together and both right wheels move together.
Moving both sides in the same direction produces straight-line motion;
driving the sides differently produces steering.

### 3. PWM speed control

The program uses ESP32's LEDC peripheral with these settings:

| PWM parameter | Value |
| --- | --- |
| Frequency | 5 kHz |
| Resolution | 8 bits |
| PWM range | 0–255 |
| Initial value | 150 |
| Initial commanded duty | Approximately 58.8% |
| Right channel | 0 |
| Left channel | 1 |

The duty-cycle percentage is the PWM setting divided by 255, multiplied by
100. Actual wheel RPM depends on the motor rating, battery voltage,
driver, wheel loading and terrain; it is not measured by this sketch.

### 4. Stopping

`stopCar()` clears the direction signals and sets both PWM channels to
zero. The included `gradualStop()` function decreases the PWM in steps of
five with a 50 ms delay, but it is commented out in the Gamepad branch of
the original code and is not executed.

## Firmware limitations and commissioning checklist

The included source is preserved as supplied. It was reviewed for
documentation, not compiled or hardware-tested during preparation of this
repository package.

**Do not rely on the original sketch to stop the rover automatically on
release or Bluetooth disconnection.** When no direction or Square button
is pressed, the motor outputs are not explicitly cleared. Square also
comes after directional checks, so it does not override a held direction.
There is no validated communication-loss watchdog. The sketch also changes
the speed setting repeatedly while a speed button is held.

Before operating on the ground:

- Implement and test a default-stop (dead-man) behavior when no movement
  command is active, and a verified BLE command-freshness/connection-loss
  timeout that disables the driver.
- Give the stop command priority over motion and add suitable direction
  change handling to avoid abrupt reversal currents.
- Confirm that driver outputs are disabled during boot, reset, shutdown,
  communication loss and unexpected firmware states.
- Use a readily accessible independent motor-power cutoff and a clear test
  area, away from people and moving-wheel pinch points.
- Check both motors on each side rotate together; verify forward, reverse
  and actual Left/Right response at low PWM.
- Confirm that the stop command, physical cutoff and failsafe function
  reliably before lowering the rover to the ground.
- Check motor-driver and battery limits with the real components and avoid
  prolonged stalls.

These are recommended improvements and checks, not features already
implemented by the original sketch.

## Folder structure

```text
esp32/
├── README.md    # ESP32 implementation and setup
└── esp32.ino    # Original supplied Arduino sketch
```

The sketch filename matches the Arduino sketch directory; its content has
not been modified.

## Future improvements

- Add reliable joystick release and Bluetooth-loss failsafes.
- Smooth acceleration/deceleration and rate-limit speed button adjustments.
- Add encoder feedback for matched left/right speed.
- Improve traction, weight distribution and terrain stability.
- Record component specifications, chassis drawings and test results.

## References

- [General Sand Rover information and competition references](../README.md)
- [STEMpedia — Dabble Gamepad documentation](https://ai.thestempedia.com/docs/dabble-app/gamepad-module/)
- [STEMpedia — DabbleESP32 library](https://github.com/STEMpedia/DabbleESP32)
- [Espressif — Arduino ESP32 2.x to 3.x migration guide](https://docs.espressif.com/projects/arduino-esp32/en/latest/migration_guides/2.x_to_3.0.html)
- [Pololu — selecting motor and power supply for a motor controller](https://www.pololu.com/docs/0J73/4.1)

## About the Developers

Project: Sand Rover, IoT & Embedded Systems Domain, ELabs, KIIT.  
Original sketch: supplied by the project contributor.  
Add the original team members' names and contributions before publication.
For public sharing, confirm the original authors' permission and follow the
repository's applicable license.

---

**ELabs | Learn. Build. Innovate. Share.**
