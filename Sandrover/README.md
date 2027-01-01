# Sand Rover — Four-Wheel Drive All-Terrain Robot

**ELabs | IoT & Embedded Systems Domain**  
School of Electronics Engineering, KIIT Deemed to be University, Bhubaneswar

## Overview

A Sand Rover is a remotely controlled mobile robot designed to travel
over loose sand, uneven surfaces, inclined paths and other challenging
terrain. It combines mechanical design, traction, motor control,
wireless communication and power management to move efficiently while
maintaining stability.

This project documents a four-wheel-drive rover developed for the
Sand Rover competition at Kshitij, IIT Kharagpur. Four geared DC motors
drive the wheels, with two motors on each side connected in parallel.
The left and right motor pairs are controlled independently through
differential drive (skid steering).

This repository provides two alternative methods of controlling a rover
with this type of drivetrain. Choose the implementation that matches
your electronics and control requirements.

## Choose an implementation

| Implementation | Wireless control | Motor control | Programming |
| --- | --- | --- | --- |
| [ESP32 Bluetooth-controlled rover](esp32/README.md) | Smartphone using Dabble BLE | Two H-bridge driver channels; PWM and direction signals | Arduino C++ sketch |
| [FlySky FS-i6 / ESC-controlled rover](flysky/README.md) | FlySky FS-i6 and FS-iA6B, 2.4 GHz radio | Two bidirectional brushed ESCs | No custom code; transmitter setup and mixing |

The mechanical principles and parallel motor connections are common to
both implementations. The control devices, signal interfaces, power
connections and configuration procedures differ.

The ESP32 sketch does not directly control a conventional servo-input
RC ESC. Select the appropriate control architecture instead of treating
the two electronic interfaces as interchangeable.

## About the Kshitij Sand Rover competition

Sand Rover is a terrain-navigation robotics challenge organized at
Kshitij, the technical and management festival of IIT Kharagpur.
The goal is to carry a payload over an obstacle course, completing
the track efficiently while minimizing loss of material.

The [official Kshitij competitions page](https://ktj.in/events) describes
a challenge carrying 500 g of coarse aggregate over loose sand, rollers,
see-saws, slopes and hanging bridges.

### Competition specifications (2026 edition)

| Parameter | Published competition specification |
| --- | --- |
| Maximum rover dimensions | 40 cm × 30 cm × 30 cm |
| Maximum rover mass | 2 kg, excluding the sand |
| Payload | 500 g |
| Maximum supply voltage | 24 V |
| Control method | Wireless |
| Payload container | Wooden box, 10 cm × 10 cm × 5 cm |
| Minimum box thickness | 3 mm |
| Payload container location | On top of the rover |
| Inclined course section | Up to 25° |
| Hanging bridge length | 100 cm |

Source: [2026 event listing published by IIT Kharagpur on Unstop](https://unstop.com/competitions/sand-rover-kshitij-2026-iit-kharagpur-1612917/amp).

The 2026 listing describes qualification by abstract, an initial course
with a closed payload box, and a final with an open-top carrier. The final
assesses successful obstacle traversal, retained payload and completion
time within a five-minute limit.

**These are historical competition limits, not the measured dimensions
of the ELabs rover.** The official competitions page was consulted on
31 December 2026; the detailed 2027 rulebook was not independently verified.
Consult the latest official problem statement before entering another
edition. The 24 V ceiling is a competition restriction, not a recommended
operating voltage for the motors.

## General components

The following list describes the shared hardware for a four-motor rover.
The exact parts and quantities required depend on the selected
implementation.

| Component | Quantity | Purpose |
| --- | ---: | --- |
| Brushed geared DC motors | 4 | Drive the four wheels |
| Wheels with suitable tread | 4 | Provide traction and reduce sinking on loose sand |
| Chassis and motor mounts | 1 set | Support and protect the drivetrain and payload |
| Battery | 1 | Supplies motor and controller power through suitable circuitry |
| Independent motor controller channels | 2 | Control the direction and speed of each side |
| Wireless controller and receiver | 1 system | Receives commands from a smartphone or radio transmitter |
| Suitable regulated control supply | 1 | Powers the ESP32 or RC receiver as required |
| Power switch and inline fuse | 1 set | Power isolation and overcurrent protection |
| Connectors, wires and heat-shrink tubing | As required | Secure electrical connections |
| Payload container | 1 | Carries sand or coarse aggregate |
| Compatible charger and battery monitoring/protection | As required | Supports the selected battery chemistry |

The previously documented ESP32 rover uses **four 500 RPM Johnson geared
DC motors**. This is a supplied project detail, not a competition requirement.
The FlySky variant can use the same motors if the ESCs and battery are
compatible. The original FlySky design also proposed lower-speed,
12 V geared motors in the 100–300 RPM range as an alternative.

Exact motor voltage and current, battery capacity, wheel size, mass and
chassis dimensions were not provided; verify these for the actual build.

## General system architecture

```mermaid
flowchart TD
    U[Remote controller] -->|Wireless commands| R[Control / receiver system]
    R --> L[Left motor control channel]
    R --> D[Right motor control channel]
    L --> LF[Left front motor]
    L --> LR[Left rear motor]
    D --> RF[Right front motor]
    D --> RR[Right rear motor]
    B[Battery] --> P[Protection and power distribution]
    P --> L
    P --> D
    P --> V[Compatible regulated control supply]
    V --> R
```

Depending on the implementation, the control/receiver system is either the
ESP32 or the FlySky receiver. Motor control is performed by H-bridge
driver channels or reversible brushed ESCs.

## How a Sand Rover works

The two sides of the rover can be driven independently. Moving both
sides in the same direction at similar speeds produces straight motion.
A difference between left and right speed produces a turn, without a
separate steering servo.

| Intended motion | Left wheel pair | Right wheel pair |
| --- | --- | --- |
| Forward | Forward | Forward |
| Backward | Reverse | Reverse |
| Gentle left turn | Slower forward | Faster forward |
| Gentle right turn | Faster forward | Slower forward |
| Pivot left (if supported) | Reverse | Forward |
| Pivot right (if supported) | Forward | Reverse |
| Stop | Neutral / disabled | Neutral / disabled |

This describes general differential-drive behaviour. The ESP32 sketch's
original Left/Right commands and the FlySky mixer settings must be verified
against the actual wiring; neither implementation should be assumed to
perform every possible motion in this table as supplied.

## Parallel motor wiring

Connect the two brushed motors on the left side in parallel across one
motor-controller channel, and the two brushed motors on the right side
across the other channel.

```text
LEFT MOTOR PAIR                          RIGHT MOTOR PAIR

Left channel OUT A ──┬── Left front A   Right channel OUT A ──┬── Right front A
                      └── Left rear  A                         └── Right rear  A

Left channel OUT B ──┬── Left front B   Right channel OUT B ──┬── Right front B
                      └── Left rear  B                         └── Right rear  B
```

The same-side motor leads with matching intended polarity are joined
together. The controller reverses output polarity when reversing direction,
so the motor outputs are labelled A/B instead of permanent positive/negative.

- Verify that both wheels on a side propel the chassis in the same intended
  direction. Mirrored motor mounting may require reversing individual leads.
- Keep the left and right motor-output pairs isolated.
- Never connect a switched motor-output terminal directly to battery
  positive or ground.
- This diagram applies to two-wire **brushed DC motors**. Conventional
  brushless motors normally need their own compatible three-phase ESC.

## Motor driver and power selection

In a parallel connection, both motors see the same channel voltage, and
the total current is the sum of both branch currents.

```text
I_left  = I_left_front  + I_left_rear
I_right = I_right_front + I_right_rear
```

If identical motors have a stall current of 5 A each at the intended
voltage, a pair can demand around 10 A at stall. This is an illustrative
example, not the verified current of the Johnson motors.

Select driver/ESC channels, battery, switch, fuse, connectors and wires
based on the actual motor and power ratings. Account for startup, steering,
stall conditions and cooling; never select a driver based on RPM alone.
A conservative driver-sizing target is the combined stall current per
channel. Avoid sustained stalls and abrupt reversals.

The motor power must come through the motor controllers, not through the
ESP32 GPIO or the radio receiver. Use a compatible regulated control
supply and verify the exact wiring in the selected implementation.

## Mechanical design

| Design aspect | Recommendation |
| --- | --- |
| Chassis | Lightweight, rigid and resistant to twisting |
| Wheel layout | Four driven wheels with secure motor mounting |
| Wheel tread | Wide, grippy wheels appropriate for loose sand |
| Ground clearance | Adequate clearance to reduce chassis drag |
| Centre of gravity | Keep heavy parts low and centrally located |
| Motor selection | Balance usable torque, speed, wheel size and current |
| Payload container | Securely mount and balance the container as required by the event |
| Electronics | Protect against sand ingress while allowing effective cooling |
| Serviceability | Accessible power cutoff, connectors and secured wiring |

A light chassis and adequate wheel contact area can help reduce sinking.
Gentle acceleration and steering help prevent unnecessary digging and
large drivetrain loads.

### Actual project measurements

| Parameter | Known / to be recorded |
| --- | --- |
| Number of motors | 4 |
| Motor arrangement | Two parallel pairs, one per side |
| Documented ESP32 rover motor | Johnson geared DC motor, 500 RPM |
| Actual rover dimensions | Not provided |
| Actual mass without payload | Not provided |
| Wheel diameter and width | Not provided |
| Motor voltage and stall current | Not provided |
| Battery specifications | Verify for each variant |

Record actual measurements, component part numbers and test results before
claiming compliance with competition limits.

## General safety and testing

Before lowering the rover to the ground, securely support the chassis with
all wheels clear of the surface and verify:

- Correct power and motor wiring, regulator output and component ratings.
- Proper wheel rotation and steering at low speed.
- Both sides stop when the control is released or communication is lost.
- Motor power can be removed by an independently accessible cutoff.
- No unexpected movement at startup, reset, shutdown or reconnection.
- No overheating or sustained motor stalls during supervised terrain trials.

Use an appropriately sized fuse near the battery, disconnect the battery
before rewiring and verify its voltage, discharge rating and charging
requirements. If a LiPo is used, use appropriate cell protection and a
compatible balance charger; do not charge unattended or use damaged packs.

The ESP32 original sketch does **not** have a reliable release-to-stop or
communication-loss failsafe. Review the
[firmware limitations](esp32/README.md#firmware-limitations-and-commissioning-checklist)
before operation. The FlySky variant needs its receiver failsafe configured
and tested for both motor channels. None of these commissioning tests were
performed while preparing this documentation.

## Repository structure

```text
sandrover/
├── README.md
├── esp32/
│   ├── README.md
│   └── esp32.ino
└── flysky/
    └── README.md
```

- [ESP32 implementation](esp32/README.md): GPIO assignments, Dabble setup,
  original Arduino sketch, PWM operation and firmware limitations.
- [FlySky implementation](flysky/README.md): receiver and BEC connections,
  transmitter mixing, ESC calibration and failsafe configuration.

## Future development

- Document the exact chassis dimensions, motor ratings and component models.
- Compare both control methods under identical terrain and payload conditions.
- Add measured performance and traction tests.
- Improve power management, acceleration control and fail-safe behaviour.
- Explore encoder feedback or telemetry for more precise rover control.

## References

- [Kshitij — official competitions website](https://ktj.in/events)
- [IIT Kharagpur — 2026 Sand Rover event listing on Unstop](https://unstop.com/competitions/sand-rover-kshitij-2026-iit-kharagpur-1612917/amp)
- [Pololu — motor, power supply and motor-controller selection](https://www.pololu.com/docs/0J73/4.1)
- [ESP32 implementation references](esp32/README.md#references)
- [FlySky implementation references](flysky/README.md#references)

## Project credits

**Domain:** IoT & Embedded Systems, ELabs  
**Institution:** School of Electronics Engineering, KIIT Deemed to be University  
**Project:** Sand Rover

The original ESP32 sketch is supplied by the project contributor.
The FlySky variant is documented as an alternative reference design.
Add the original team members' names and contributions before publication.
Follow the repository's applicable license and obtain contributor permission
where required.

---

**ELabs | Learn. Build. Innovate. Share.**
