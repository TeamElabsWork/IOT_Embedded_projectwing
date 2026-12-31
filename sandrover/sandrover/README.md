# Sand Rover — ESP32 Bluetooth-Controlled 4WD Rover

**ELabs | IoT & Embedded Systems Domain**  
KIIT Deemed to be University, Bhubaneswar

## Overview

This project documents a four-wheel-drive, remotely operated sand rover used
for the Sand Rover robotics competition at Kshitij, IIT Kharagpur. The rover
uses four 500 RPM Johnson geared DC motors, an ESP32 development board and
two independently controlled motor-driver channels. A smartphone running the
Dabble application acts as the wireless controller.

The four motors are grouped into two pairs, one pair on each side of the
chassis. The motors in each pair are connected in parallel so that each side
can be driven together. By operating the left and right sides independently,
the rover can move forward, reverse and steer without a separate steering
servo. This arrangement is commonly referred to as skid-steer or
differential-drive control.

The included Arduino sketch is the original code supplied for this project.
It is intended for ESP32 motor control using Bluetooth Low Energy (BLE)
through the Dabble Gamepad module.

## About the Kshitij Sand Rover Competition

Sand Rover is a terrain-navigation challenge at Kshitij, IIT Kharagpur's
technical and management festival. Participants build a rover that transports
a sand or coarse-aggregate payload across a difficult obstacle course while
limiting lost material and completing the course efficiently.

The [official Kshitij competitions page](https://ktj.in/events) describes a
500 g aggregate transportation challenge with terrain such as sand, rollers,
tilting platforms, slopes and a suspended bridge.

### Competition specifications (2026 edition)

The following historical limits are from the
[2026 event listing on Unstop, published by IIT Kharagpur](https://unstop.com/competitions/sand-rover-kshitij-2026-iit-kharagpur-1612917/amp).
They are **competition limits, not measured dimensions of this particular
rover**. The rules of another edition may differ.

| Parameter | 2026 specification |
| --- | --- |
| Maximum rover size | 40 cm × 30 cm × 30 cm |
| Maximum rover mass | 2 kg, excluding the sand payload |
| Maximum supply voltage | 24 V (competition ceiling, not the recommended motor voltage) |
| Payload | 500 g of sand |
| Communication | Wireless |
| Payload container | Wooden box, 10 cm × 10 cm × 5 cm |
| Carrier material thickness | At least 3 mm |
| Carrier position | On top of the rover |
| Inclined course section | Up to 25° |
| Suspended bridge length | 100 cm |

The 2026 listing describes a qualifying abstract, followed by a preliminary
arena run with a covered container and a final run with an uncovered
container. The final evaluates obstacle traversal, retained payload and
elapsed time, with a five-minute limit. The exact drawing, scoring,
touch penalties, allowed construction materials, voltage conditions and
inspection procedure should be checked directly against the problem
statement for the edition you enter.

The official competitions page was consulted on 31 December 2026. The
detailed 2027 dimensional rulebook was not independently verified; do not
assume the 2026 limits automatically carry over.

## Hardware components

| Component | Quantity | Purpose |
| --- | ---: | --- |
| ESP32 development board | 1 | Receives BLE commands and generates motor-control signals |
| Johnson geared brushed DC motor, 500 RPM | 4 | Drives the four wheels |
| Suitable motor-driver channels (dual H-bridge or two independent brushed DC drivers) | 2 | Controls the direction and PWM of each side |
| Rover wheels with adequate tread | 4 | Provides traction on loose ground |
| Chassis and motor mounts | 1 set | Supports the drivetrain, payload and electronics |
| Battery with suitable voltage and discharge rating | 1 | Powers the rover's electrical system |
| Regulated supply for ESP32 | 1 | Supplies the controller as required by its board |
| Power switch, appropriately rated fuse and wiring | 1 set | Provides power distribution and isolation |
| Sand carrier | 1 | Holds the competition payload |
| Smartphone with Dabble app | 1 | Wireless Gamepad controller |

The exact motor voltage/current, motor-driver model, battery model, chassis
dimensions, wheel diameter and rover mass were not supplied. Select or
record these based on the actual components rather than treating the
competition maximums as the rover specifications.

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

## Mechanical design

The rover uses a four-wheel layout with one driven wheel at each corner.
When designing or replicating it, keep the following points in mind:

- Use a rigid, lightweight chassis and secure all four motor mounts.
- Keep the battery and other heavy components low and balanced to reduce
  the tendency to tip on ramps.
- Use appropriately sized wheels and tread for loose sand and rough surfaces.
- Choose adequate ground clearance and avoid excessive overhangs.
- Centre and securely mount the payload carrier as permitted by the event.
- Leave room for wiring, access to the power switch and strain relief.
- Weigh and measure the fully assembled rover, separately accounting for the
  payload according to the event rules.

### Actual rover measurements

Fill these values in from the completed rover if publishing the mechanical
design.

| Parameter | This rover |
| --- | --- |
| Length × width × height | Not measured/provided |
| Mass without sand | Not provided |
| Wheel diameter | Not provided |
| Motor speed rating | 500 RPM |
| Number of driven wheels | 4 |
| Drive arrangement | Two motor pairs, connected in parallel per side |

## Motor wiring

There are two motors on the left side and two on the right side. Each
same-side pair shares a single bidirectional motor-driver output.

- Connect both left motors in parallel to the left channel.
- Connect both right motors in parallel to the right channel.
- Keep the left and right motor-output pairs isolated from each other.
- Do not connect either switched motor-output terminal directly to the
  battery positive or ground. Use the driver's motor-output terminals.

### Parallel connection diagram

```text
LEFT CHANNEL                         RIGHT CHANNEL

L_OUT_A ──┬── Left front A           R_OUT_A ──┬── Right front A
          └── Left rear  A                     └── Right rear  A

L_OUT_B ──┬── Left front B           R_OUT_B ──┬── Right front B
          └── Left rear  B                     └── Right rear  B
```

For the wiring arrangement described in this project, the positive-marked
leads of each same-side motor pair are joined to one output and the
negative-marked leads to the other. Because the H-bridge reverses polarity,
the outputs are labelled A and B rather than permanent positive and
negative. Check actual wheel rotation with the wheels raised: mirrored
motor mounts or different terminal markings may require reversing the
leads of an individual motor or a whole side. Both wheels on a side must
drive the chassis in the same intended direction.

### Why parallel instead of series?

Each motor in a parallel pair sees the same applied channel voltage.
The driver supplies the sum of both branch currents:

```text
I_left  = I_left_front  + I_left_rear
I_right = I_right_front + I_right_rear
```

At startup or when a wheel is blocked in sand, current can rise sharply.
Choose driver channels, battery, fuse, connectors and wiring using the
actual voltage, combined motor stall-current ratings and expected operating
conditions. A conservative driver-sizing target is combined stall current
per channel; verify the driver's continuous rating, cooling and protection
as well. The 500 RPM label alone does not establish current or voltage
requirements. Avoid sustained stalls.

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

1. Extract this folder and open `sandrover.ino` in Arduino IDE.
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

## Repository structure

```text
sandrover/
├── README.md        # Project documentation and wiring guide
└── sandrover.ino    # Original ESP32 Arduino sketch
```

## Future improvements

- Add reliable joystick release and Bluetooth-loss failsafes.
- Smooth acceleration/deceleration and rate-limit speed button adjustments.
- Add encoder feedback for matched left/right speed.
- Improve traction, weight distribution and terrain stability.
- Record component specifications, chassis drawings and test results.

## References

- [Kshitij — official competitions website](https://ktj.in/events)
- [Kshitij 2026 — Sand Rover event listing (IIT Kharagpur, on Unstop)](https://unstop.com/competitions/sand-rover-kshitij-2026-iit-kharagpur-1612917/amp)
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
