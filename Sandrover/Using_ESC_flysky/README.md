# Sand Rover — FlySky FS-i6 & ESC-Controlled 4WD Rover

**ELabs | IoT & Embedded Systems Domain**  
KIIT Deemed to be University, Bhubaneswar

[← Back to Sand Rover overview](../README.md) | [ESP32 / Bluetooth alternative](../esp32/README.md)

## Overview

This Sand Rover implementation uses a **FlySky FS-i6 radio transmitter,
FS-iA6B receiver and two bidirectional brushed electronic speed controllers
(ESCs)**. Custom microcontroller firmware is not required: direction and
speed mixing are handled by the transmitter, while the ESCs drive the two
parallel motor pairs.

For competition specifications, common mechanical components, chassis
design and the shared drivetrain, see the
[main Sand Rover README](../README.md). This is a reference configuration
and must be verified against the actual hardware.

## Key features

- Four-wheel drive with independent left and right motor pairs.
- 2.4 GHz wireless radio control using the FlySky AFHDS 2A system.
- Forward, reverse, differential steering and proportional speed control.
- One-stick operation using transmitter-side elevon mixing.
- No custom firmware or programming required.
- Two independent brushed ESC channels.
- Configurable receiver failsafe for radio signal loss.
- Compact drivetrain suitable for payload-carrying rover designs.

The failsafe and all other operating features must be configured and
verified on the actual hardware before use.



## Implementation-specific hardware

Start with the [common hardware list](../README.md#general-components).
For this version, use the following radio-control electronics.

| Component | Qty | Purpose / selection |
| --- | ---: | --- |
| FlySky FS-i6 transmitter | 1 | 2.4 GHz, six-channel radio control |
| FlySky FS-iA6B receiver | 1 | Receives AFHDS 2A commands and provides individual servo PWM outputs |
| Bidirectional brushed DC ESC | 2 | One per side, rated for combined motor current and actual battery voltage |
| 3S LiPo battery (example) | 1 | 11.1 V nominal, 12.6 V fully charged; only if all components support it |
| Compatible BEC / regulated receiver supply | 1 | Powers the receiver; may be built into one ESC |

The battery is only an example selection, not a verified requirement.

### Motor selection and assumptions

The earlier ESP32-controlled ELabs Sand Rover was described as using
four 500 RPM Johnson geared DC motors. If adapting that same chassis,
the motors may be retained provided the ESCs and battery are compatible
with their actual ratings.

The original FlySky documentation proposed an example alternative of
12 V, high-torque motors rated around 100–300 RPM. That is a design
suggestion, not a measured specification for this variant. Motor torque,
gear ratio, wheel diameter, stall current and the required terrain speed
are more important than RPM alone.

The exact ESC model, motor ratings, battery capacity, installed wheel
diameter and actual chassis dimensions of the FlySky variant were not
supplied. Verify these before selecting components or applying power.

## System architecture

```mermaid
flowchart TD
    TX[FlySky FS-i6 transmitter] -->|2.4 GHz AFHDS 2A| RX[FS-iA6B receiver]
    RX -->|CH1 servo signal| EL[Left brushed ESC]
    RX -->|CH2 servo signal| ER[Right brushed ESC]
    EL --> LF[Left front motor]
    EL --> LR[Left rear motor]
    ER --> RF[Right front motor]
    ER --> RR[Right rear motor]
    BAT[Battery] --> F[Fuse and motor-power switch]
    F --> EL
    F --> ER
    EL -->|One compatible regulated BEC| RX
```

The transmitter converts stick movement into two independent channel
commands. The receiver delivers these as RC servo control pulses, and the
ESCs convert the signals into motor power and direction.

The diagram assumes the left ESC has a suitable BEC. The right ESC's BEC
must not feed the same receiver rail at the same time unless both supplies
are explicitly designed and approved for parallel operation.

## Working principle

### 1. Radio communication

The FS-i6 transmitter sends control information using the AFHDS 2A radio
protocol. The FS-iA6B receiver decodes the commands and outputs separate
RC servo PWM signals on the selected channels.

These signals specify the requested motor direction and speed. They are
not the high-current motor PWM outputs; the ESC produces those internally.

### 2. Differential-drive control

Each side has two motors connected in parallel to its own brushed ESC.
The two sides can run independently to move and steer the rover. See the
[shared motion table](../README.md#how-a-sand-rover-works).

Actual response depends on wiring, transmitter mixing, ESC mode and wheel
grip. Avoid aggressive pivot turns that cause digging or excessive current.

### 3. Transmitter mixing

A useful conceptual model for differential steering is:

```text
Left command  = throttle + steering
Right command = throttle - steering
```

The sign convention here defines positive steering as a right turn.
Commands must be limited to the supported channel range. The physical
ESC connections and channel reversal settings determine the actual
direction. The FS-i6 elevon mixer implements the required combined
stick inputs without Arduino programming.

### 4. Speed control

A bidirectional RC ESC normally interprets a centred servo command as
neutral, with movement to either side of neutral requesting forward or
reverse power. The exact neutral position, deadband, endpoint values
and brake behaviour depend on the ESC model.

Motor speed varies with stick position, load, voltage and terrain.
No encoder-based speed regulation is assumed in this design.

## Electrical connections

### Battery and ESC power wiring

```text
Battery (+)
    |
  Inline fuse (near battery)
    |
  Motor-power switch
    |
    +-------------------- ESC Left power (+)
    |
    +-------------------- ESC Right power (+)

Battery (-)
    |
    +-------------------- ESC Left power (-)
    |
    +-------------------- ESC Right power (-)
```

Choose the battery, fuse, switch, connectors, wiring and ESCs as a complete
electrical system. The fuse must protect the wiring and be appropriately
rated for the expected current and startup transients. Disconnect the
battery whenever changing wiring.

### Parallel motor connections and ESC sizing

Connect the left pair to the left ESC's two motor outputs and the right
pair to the right ESC. See the
[shared parallel wiring diagram](../README.md#parallel-motor-wiring) and
[motor current calculation](../README.md#motor-driver-and-power-selection).

Each ESC must handle the combined current of its two motors, including
startup and stall conditions. A conventional brushed ESC reverses the
polarity of its motor outputs. Do not connect motor outputs to battery
positive or ground, join the two ESC outputs, or change the wiring while
the battery is connected.

With the rover safely raised, check that the motors on each side cooperate.
If a motor is fighting the other, correct that individual brushed motor's
polarity with the power disconnected.

### Brushed versus brushless ESCs

This wiring arrangement is for **brushed DC motors with two motor leads**.
Conventional brushless motors use three-phase connections and generally
need one suitably rated reversible brushless ESC per motor. Do not connect
two ordinary brushless motors in parallel to one brushless ESC.

## Receiver and BEC wiring

| Connection | Receiver port | Signal | Receiver power |
| --- | --- | --- | --- |
| Left ESC | CH1 | Connected | Compatible BEC positive and ground connected |
| Right ESC | CH2 | Connected | BEC positive disconnected and insulated; ground retained |
| Receiver supply | Shared receiver power rail | — | One compatible regulated supply only |

```text
Left ESC control plug           FS-iA6B           Right ESC control plug
Signal -----------------------> CH1 S
BEC +5 V ---------------------> CH1 +
Ground -----------------------> CH1 -

                               CH2 S <----------- Signal
                               CH2 +             BEC positive isolated
                               CH2 - <----------- Ground
```

Check the labelled signal, positive and ground pins on the receiver and
ESC documentation rather than relying only on wire colours.

A BEC (Battery Eliminator Circuit) regulates battery power for the
receiver. A nominal 5 V compatible BEC is a sensible starting point for
this configuration if it provides sufficient current.

FlySky's published FS-iA6B specification lists a 4.0–8.4 V receiver
supply range. Check the documentation for your specific receiver revision
and all connected equipment. Use a suitable regulated voltage that every
connected device supports; **never connect the example 3S battery directly
to the receiver**.

When two ESCs contain ordinary BECs, isolate one positive supply lead from
the receiver plug while leaving its signal and ground intact. If using a
separate regulated BEC, isolate the positive BEC leads from both ESCs
unless the manufacturers specifically approve another arrangement.
Do not connect regulator outputs together without confirming compatibility.

## FlySky transmitter configuration

### 1. Bind the transmitter and receiver

If the receiver is already bound and works with your transmitter, skip
this step.

1. Keep motor power isolated or disconnect the motor leads.
2. Confirm the radio and receiver are using the compatible AFHDS 2A protocol.
3. Follow the FS-i6 and FS-iA6B manual to enter receiver binding mode
   (typically using the bind plug in the B/VCC port while powering the
   receiver through a suitable supply).
4. Initiate binding on the transmitter using its BIND key procedure.
5. Confirm successful binding using the device indicators, power off,
   remove the bind plug and restart according to the manual.
6. Verify CH1 and CH2 respond on the transmitter display and receiver outputs.

Receiver and transmitter revisions may have different binding procedures;
use the manual supplied with your hardware.

### 2. Enable one-stick driving

With the rover motor power disconnected:

1. Select a suitable model memory and the supported aircraft model type
   if required to expose the elevon mixer.
2. Confirm Mode 2 stick assignment so the right stick axes correspond
   to aileron and elevator (CH1 and CH2).
3. Hold **OK** to open the FS-i6 menu.
4. Open **Functions setup → Elevon** and enable the mixer.
5. Use the channel monitor to adjust the mixing percentages and direction
   settings so forward/reverse and steering combine correctly.
6. Hold **CANCEL** to save the settings.

If available, begin with conservative endpoints and a lower steering
mix to avoid abrupt movement. Confirm both CH1 and CH2 return to their
required ESC neutral values when the spring-centred stick is released.
An exact universal mix percentage cannot be specified without testing your
hardware and firmware version.

The expected right-stick controls in a correctly configured Mode 2 setup
are:

| Stick movement | Expected response |
| --- | --- |
| Up | Forward |
| Down | Reverse |
| Left | Turn left |
| Right | Turn right |
| Centre | Both sides neutral |

### 3. ESC calibration

Configure each ESC individually using its manufacturer instructions.

- Select a reversible operating mode suitable for the rover.
- Confirm whether reverse requires a braking step; choose direct reversible
  control only where the ESC supports it.
- Set the correct battery chemistry and cell-count/low-voltage protection.
- Calibrate forward, reverse and neutral endpoints as required.
- Ensure the wheels are raised and the chassis is stable while testing.
- Confirm that both ESCs remain stopped at neutral.

The ESC model was not specified, so no model-specific calibration button
or stick sequence is assumed here.

### 4. Configure the radio failsafe — mandatory

A radio failsafe is essential to prevent uncontrolled movement if the
transmitter and receiver lose communication.

1. Find the failsafe menu in the transmitter's receiver settings; on
   relevant FS-i6 firmware it is under **System setup → RX setup → Failsafe**.
2. Enable explicit failsafe values for **both CH1 and CH2**.
3. Set each channel to its verified ESC neutral/stop value rather than
   relying on its previous command or an unspecified OFF setting.
4. Save the settings and confirm they have been applied.
5. Securely raise all wheels and keep an independent motor-power cutoff
   accessible. Run at a low command, then deliberately switch off the
   transmitter to simulate link loss.
6. Both sides must stop promptly and remain stopped. Also verify behaviour
   on receiver power interruption, ESC reset and radio reconnection.
7. If either side continues to drive or restarts unexpectedly, disconnect
   motor power and correct the configuration before any ground test.

A transmitter failsafe is not a substitute for an independent power cutoff.
FlySky's official failsafe guidance is linked in the references.

## Receiver installation and mechanical notes

Follow the [general chassis design recommendations](../README.md#mechanical-design)
and keep the actual vehicle measurements with the project records.

Position the receiver antennas according to FlySky guidance, away from
motors and conductive obstructions. Protect the electronics from sand,
secure the wiring and leave adequate cooling for both ESCs.

The exact motor ratings, ESC models, battery capacity and actual chassis
dimensions of this configuration remain to be verified.

## Testing and commissioning

Use a stable support so the wheels cannot contact the ground during initial
testing. Keep people clear of wheels and the vehicle's travel path.
With neutral commands and according to the manuals, normally power on
the transmitter first, then the rover. Power down the rover before
switching off the transmitter.

| Test | Expected result |
| --- | --- |
| Power-up with centred stick | No unintended motor movement |
| Forward command | Four wheels drive the rover forward |
| Reverse command | Four wheels drive the rover backward |
| Left/right commands | Steering follows the intended direction |
| Release stick | Both ESCs return to neutral |
| Transmitter signal loss | Both motor pairs stop and stay stopped |
| Radio reconnection | No uncontrolled restart |
| Independent power cutoff | Motor power can be removed reliably |
| Short supervised terrain run | Stable control, no excessive heat or current |
| Payload trial | Secure load, acceptable traction and stability |

The table contains expected acceptance criteria, not completed test results.

## Troubleshooting

| Problem | Possible cause and corrective action |
| --- | --- |
| Rover fails to respond | Confirm battery, fuse, switch, receiver power, binding and correct PWM ports |
| One side runs backward | Check the side's channel reversal and motor polarity with motor power disconnected |
| Motors on one side fight each other | Correct one brushed motor's lead polarity |
| Left/right steering is reversed | Check channel assignment and mixer sign; correct and retest |
| Rover creeps at neutral | Check centred channel output, trims, ESC calibration and neutral deadband |
| Rover stops unexpectedly | Check battery voltage protection, ESC overcurrent/thermal protection and radio connection |
| Receiver resets when motors start | Check regulated receiver supply capacity, wiring, interference and voltage sag |
| ESC or motors overheat | Reduce mechanical loading, check combined motor current and confirm cooling |
| Wheels dig into sand | Use smoother throttle, wider treaded wheels and less aggressive turns |

## Battery and operational safety

- Use the correct battery voltage, chemistry and charging equipment for
  the actual motors and ESCs. A 3S LiPo reaches 12.6 V when fully charged.
- Enable the appropriate ESC low-voltage protection; follow the battery
  manufacturer's limits and use a suitable cell monitor. Do not use a universal cutoff threshold without verifying the battery and ESC specifications.
- Balance-charge a LiPo using a compatible charger in a suitable area,
  supervise charging and never use damaged or swollen packs.
- Keep battery wiring insulated, secure and protected with correctly rated
  components. Do not work on powered motor connections.
- Keep liquids and abrasive sand away from electrical contacts and allow
  components to cool between demanding runs.
- Use a readily accessible independent motor-power disconnect and verify
  the radio failsafe before moving the rover onto the ground.

## Future improvements

- Document the exact ESC, motor and battery ratings and test results.
- Optimize wheel diameter, tread, gear ratio and payload placement.
- Add battery and drivetrain telemetry using compatible hardware.
- Add encoder-based speed correction or a microcontroller if more precise
  control is required.
- Compare the FlySky radio-controlled variant with the ESP32
  Bluetooth-controlled variant on the same chassis and terrain.

## References

- [General Sand Rover information and competition references](../README.md)
- [FlySky FS-i6 — Official specifications and user manual download](https://www.flysky-cn.com/fsi6)
- [FlySky FS-iA6B — Official receiver specifications](https://www.flysky-cn.com/ia6b-canshu)
- [FlySky — Official receiver failsafe guidance](https://www.flysky-cn.com/journal/2021/2/21/about-the-flysky-remote-control-failsafe-function)
- [Pololu — Brushed motor controller current and supply selection](https://www.pololu.com/docs/0J73/4.1)

## Project credits

**Domain:** IoT & Embedded Systems, ELabs  
**Institution:** KIIT Deemed to be University, Bhubaneswar  
**Project:** Sand Rover — FlySky / ESC control variant

Add the original team members and their contributions before publication.
This README expands the provided reference design; the actual ESC model,
wiring, competition compliance and measured performance have not been
independently verified. No additional source code is needed for this
transmitter-mixed implementation.

---

**ELabs | Learn. Build. Innovate. Share.**
