# Smart Coffee Vending Machine

**ELabs | IoT & Embedded Systems Domain | KIIT Deemed to be University**

A Raspberry Pi reference implementation of a personalized coffee vending
machine. A returning customer can opt in to facial recognition, receive a
suggested beverage based on their previous orders, and confirm or change that
suggestion on an HDMI touchscreen. Three liquid pumps then dispense the
selected ingredients.

> **Attribution:** The project concept was developed as an academic minor by a
> former member of the IoT & Embedded Systems Domain and current President of
> ELabs. Add the original developer's name and any other contributors before
> publication. This code is an independently prepared reference implementation
> based on the described concept, not the original developer's source code.

> **Prototype status:** The application logic has automated tests and a
> hardware-free demo. The actual Pi Camera, GUI display/touch input, GPIO,
> safety hardware and physical dispensing have not been validated on the
> original machine. This is not a ready-to-install commercial appliance.

## Features

- Optional face enrollment using the Raspberry Pi Camera.
- Returning-customer recognition with Haar face detection and OpenCV LBPH.
- Local SQLite profiles and completed-order history.
- Rule-based prediction: most frequently selected available beverage, with
  recent order used as a tiebreaker.
- Touch-friendly beverage menu, guest ordering and explicit confirmation.
- Sequential liquid-pump control, software stop, cup/safety input checks,
  and bounded pump timings.
- Demo mode without a physical camera or GPIO.
- Camera test mode with actual recognition and simulated pumps.
- Local operator commands to list and delete anonymous profiles.

## System architecture

```mermaid
flowchart TD
    A[Customer at touchscreen] --> B{Choose ordering mode}
    B -->|Guest| G[Choose beverage]
    B -->|Enroll with consent| C[Capture face samples]
    C --> D[Create anonymous local profile]
    D --> G
    B -->|Recognize me| E[Pi Camera + OpenCV LBPH]
    E --> F{Stable face match?}
    F -->|No| G
    F -->|Yes| H[Read completed order history]
    H --> I[Predict preferred beverage]
    I --> G
    G --> J{Confirm order?}
    J -->|No| G
    J -->|Yes| K{All interlocks ready?}
    K -->|No| L[Stop with status message]
    K -->|Yes| M[Run pumps sequentially]
    M --> N{Cycle completed?}
    N -->|No| L
    N -->|Yes| O[Save order for enrolled profile]
    O --> P[Reset to guest screen]
```

## Hardware assumptions

The exact minor-project components were not supplied. This reference targets
a Raspberry Pi 4 or 5 running Raspberry Pi OS with Desktop, with a modern
CSI Pi Camera supported by Picamera2. The beverage recipes assume **pre-made
liquid ingredients**, not a grinder, boiler, heating element or brewing unit.
Use this only as a supervised, low-voltage bench prototype. Initial testing
should use water rather than anything intended for consumption.

| Component | Purpose |
| --- | --- |
| Raspberry Pi 4/5 and compatible power supply | Main controller |
| HDMI touchscreen (with compatible USB touch input) | Menu and ordering |
| Pi Camera and compatible CSI cable | Optional face recognition |
| 3 low-voltage DC liquid pumps | Water, prepared coffee concentrate, milk |
| 3 suitable 3.3 V logic-compatible pump-driver channels | Switch pump power |
| Separate fused supply rated for the pumps | Pump power |
| Cup-presence dry-contact switch / appropriately conditioned sensor | Cup interlock |
| Safety-loop dry-contact auxiliary contact | Feedback of safe state |
| Independently wired emergency cutoff and hardware runtime limiter | Removes pump power even if software fails |
| Tubing, reservoirs, cup and drip tray | Liquid handling |

Pump voltage, current, flow rate, drivers and power supply must match the
actual parts. The project does not specify a relay part number or assume the
pump supply is the Raspberry Pi's 5 V rail.

## GPIO assignments (BCM numbering)

| Signal | BCM GPIO | Physical header pin | Behaviour |
| --- | ---: | ---: | --- |
| Water driver input | 17 | 11 | HIGH enables driver |
| Coffee driver input | 27 | 13 | HIGH enables driver |
| Milk driver input | 22 | 15 | HIGH enables driver |
| Cup present | 23 | 16 | Dry contact closes to GND when cup is present |
| Safety feedback | 24 | 18 | Dry contact closes to GND when safety loop is healthy |
| Common signal ground (where driver architecture requires it) | GND | 6 | Ground reference |

The example assumes active-high drivers with an external pull-down keeping
each pump disabled during startup, GPIO release and power faults. Verify the
driver input logic with a meter and indicator loads before connecting pumps.
Some relay boards are active-low and **not compatible with this configuration**.
The inputs use internal pull-ups and are considered unsafe when open. A
shorted wire may defeat such a simple input, so they are not safety-rated
interlocks.

Never connect a pump directly to a GPIO pin or apply 5 V to a GPIO input.
Use appropriate rated drivers, inductive suppression, external pump power
and overcurrent protection. Keep liquids away from powered electronics.
The independent emergency cutoff and hardware timeout must remove pump power
without relying on Python, the Pi, or a GPIO signal. Do not bypass safety
devices. No mains switching or heater control is provided in this code.

## Directory structure

```text
Smart-Coffee-Vending-Machine/
├── README.md
├── main.py
├── config.py
├── settings.example.json
├── database.py
├── vision.py
├── dispenser.py
├── gui.py
├── requirements.txt
├── .gitignore
├── TEST_RESULTS.txt
└── tests/
    └── test_system.py
```

| File | Responsibility |
| --- | --- |
| `main.py` | Mode selection, startup, shutdown and operator commands |
| `config.py` | Validates GPIO configuration and recipe limits |
| `database.py` | Local profiles, samples and order history |
| `vision.py` | Face enrollment, detection, identification and demo substitution |
| `dispenser.py` | Simulated/real pump driver, interlocks and dispensing sequence |
| `gui.py` | Tkinter touchscreen interface and session management |
| `settings.example.json` | Example GPIOs, threshold and timed liquid recipes |
| `tests/test_system.py` | Automated logic tests using temporary databases and fake pumps |

## 1. Install on a Raspberry Pi

Use Raspberry Pi OS with Desktop (Bookworm or later) so that the HDMI
display, touch input and Tkinter desktop application are available.

From a terminal in the extracted project folder:

```bash
sudo apt update
sudo apt install python3-tk python3-opencv opencv-data python3-numpy python3-picamera2 python3-gpiozero
```

Use the distribution's Python (`/usr/bin/python3`), not a Python virtual
environment without access to system camera packages. On Pi 5, ensure the
GPIO Zero version and its supported GPIO backend work with your OS.

Check the camera and required Python modules:

```bash
rpicam-hello --list-cameras
/usr/bin/python3 -c "import cv2; from picamera2 import Picamera2; import gpiozero; print(cv2.__version__); assert hasattr(cv2, 'face') and hasattr(cv2.face, 'LBPHFaceRecognizer_create')"
```

The face recognizer is in OpenCV's contrib face module. If the check fails,
install an OS-compatible OpenCV build that includes contrib; do not install
conflicting pip OpenCV packages over the system camera libraries.

## 2. Run the demonstration (recommended first)

The demo uses no Pi Camera or pump GPIO. It can also run on a desktop
computer with Python 3.10+ and Tkinter installed.

```bash
python3 main.py
```

For full-screen Raspberry Pi touchscreen use:

```bash
/usr/bin/python3 main.py --fullscreen
```

- Select **Recognize me** and confirm. The demo simulates recognizing its
  most recently created synthetic profile.
- The pre-seeded synthetic profile initially suggests **Milk Coffee**.
- Change the selection if desired and select **Confirm & dispense**, then
  confirm the action. The pumps are simulated, and the status displays
  which ingredient would be dispensed.
- Use **STOP** during a cycle to test cancellation.
- Use **Create profile** to try simulated enrollment, or **Order as guest**
  to order without retaining a profile.
- After a completed cycle, the screen clears the customer session.
- Press Escape to leave full-screen mode.

No actual drinks are made in demo mode. The demo's simulated recognition
does not evaluate camera images.

## 3. Test the actual Pi Camera (no real pump outputs)

```bash
/usr/bin/python3 main.py --camera --fullscreen
```

1. Select **Create profile**, read the enrollment notice and consent if
   appropriate. Face the camera alone; vary your head angle slightly while
   it captures 15 normalized face images. Keep the anonymous profile ID.
2. Select a beverage and finish a simulated dispensing cycle so the
   profile acquires some example order history.
3. Select **Recognize me** and face the camera. The system compares
   five frames against locally enrolled faces and requires at least four
   accepted predictions of the same profile.
4. Check that the preferred beverage is suggested. Nothing is dispensed
   without explicit confirmation.
5. Test unknown consenting people, different angles, lighting, multiple
   faces, failed captures and cancellation. Adjust the threshold only after
   measuring false matches and false rejections in independent validation.

LBPH is a lightweight classical recognition baseline, not a secure identity
verification system. Its distance is not a probability or calibrated
confidence score. The example threshold of 50 is an unvalidated starting
point. Lower distances mean a closer match; a stricter threshold generally
rejects more attempts. This implementation does not include liveness
detection; a photo or video might fool it. Never use its result for
authentication, payments, authorization or sensitive decisions.

Camera-test profiles and demo profiles are separate from live profiles.

## 4. Commission the pumps (supervised bench use only)

**Do not enable live mode before the real hardware is independently checked.**
Start with all pump power physically disconnected, use indicator loads to
verify signals, and test both interlocks. Design and test a hardware cutoff,
fusing and a maximum runtime limiter that work even if the Pi crashes, hangs
or loses power. A Python cleanup handler cannot protect against all software,
electrical or mechanical failures.

1. Verify the actual hardware pin mapping, output polarity, input signal
   conditioning and safe power-up/shutdown behavior with a qualified operator.
2. Copy the example configuration to a private settings file:

   ```bash
   cp settings.example.json settings.hardware.json
   ```

3. With a supervised and appropriately protected low-voltage bench setup,
   measure each pump's water flow rate using its actual tubing and operating
   conditions. Establish a conservative maximum time and volume for the
   cup. Account for flow variation and priming. Do not run pumps dry unless
   rated for it.
4. Edit `settings.hardware.json` to use verified pins, timings and the
   validated recognition threshold. Example times are placeholders, not
   calibrated volumes. The software permits up to 10 seconds per pump
   and 25 seconds total per recipe; these are software limits only, not a
   guarantee that the volume or dispensing duration is safe for your setup.
5. Test the real cup switch, safety-loop feedback, independent emergency
   cutoff, each pump driver and the hardware timer. Test interruption while
   dispensing and confirm that a power loss does not restart a cycle.
6. Only after those checks set `"hardware_calibrated": true` in the private
   config. Do not change the default example file.

Live mode requires a separate calibrated configuration, and will not fall
back silently to live operation from demo mode:

```bash
/usr/bin/python3 main.py --hardware --settings settings.hardware.json --fullscreen
```

The touchscreen STOP button asks the software to stop; use the physical
emergency cutoff if anything appears unsafe. A completed software cycle does
not verify the actual delivered beverage volume: there is no flow sensor
or scale in this version.

For a system intended to serve people, add appropriate food-contact
components, validated cleaning and sanitization, temperature and storage
controls (especially for milk), overflow/leak detection, and professionally
reviewed electrical and mechanical safety. Do not use this prototype for
unattended or commercial dispensing.

### Example menu (illustrative durations only)

| Beverage | Water | Coffee concentrate | Milk |
| --- | ---: | ---: | ---: |
| Black Coffee | 4 s | 2 s | — |
| Milk Coffee | 3 s | 2 s | 3 s |
| Extra Milk Coffee | 2 s | 2 s | 5 s |

The pumps run one at a time in the recipe's configured order. Change both the
duration and hardware limits based on your verified physical machine.

## 5. How the prediction works

Each completed order associated with an enrolled profile is stored in
SQLite. The database counts previous orders by beverage and ranks them
by frequency. If two beverages have equal frequency, the most recently
ordered one is preferred.

For example, a customer has previously ordered milk coffee three times and
black coffee once. When their face is recognized again, milk coffee becomes
the suggested selection. They may confirm it or select another beverage.

This is a transparent historical-frequency algorithm rather than a
trained beverage-classification model. It works without a cloud service
or an internet connection. Guest orders and cancelled/failed cycles are
not saved to customer history.

## 6. Privacy and profile management

Treat face crops and order histories as sensitive personal data. Camera
capture is initiated only after explicit selection and consent; there is
no continuous surveillance. Profiles have anonymous IDs and do not request
names, phone numbers or payment details. A user can always order as a guest.

The app uses separate local data directories:

- `~/.elabs-coffee/demo/` — synthetic demonstration data
- `~/.elabs-coffee/camera-test/` — real face samples, simulated orders
- `~/.elabs-coffee/hardware/` — actual face samples and completed cycles

On Linux, the program restricts the mode's directory and database to the
current account (0700/0600). The database is **not encrypted by the app**.
A production deployment would need appropriate access controls, encryption,
consent and retention controls, and an operator process for withdrawal.

Close the vending app before using profile administration commands.
For the camera-test database:

```bash
python3 main.py --camera --list-profiles
python3 main.py --camera --delete-profile 1
```

For the hardware database:

```bash
python3 main.py --hardware --list-profiles
python3 main.py --hardware --delete-profile 1
```

Replace 1 with the verified profile ID belonging to the requesting person.
Profile deletion removes associated samples and order history from the active
SQLite database and compacts the file. This does not guarantee erasure from
flash storage, previous backups or copies. Run administration locally under
the trusted operator account only.

**Before publishing to GitHub:** Obtain the original developer's permission
and credit all contributors. Do not commit real face images, recognized
profiles, order histories, databases, local configuration, credentials or
private machine data. The provided .gitignore helps but does not replace
checking the files staged for commit.

## 7. Run the automated tests

```bash
python3 -m unittest discover -s tests -v
```

Tests cover profile enrollment and deletion, isolated order histories,
frequency and recency prediction, unknown/unstable identity rejection,
simulated end-to-end ordering, recipe/pin validation, sequential pumping,
open interlocks, mid-cycle cancellation, simulated driver errors and
concurrent-order prevention.

The packet includes the actual test output. These tests validate logic in
a non-hardware environment, not face accuracy, screen layout, real GPIO
behavior, delivered volumes or safety hardware. Physical integration and
end-to-end acceptance testing remain necessary.

## Known limitations and future work

- No automatic dispensing based solely on face recognition.
- One face at a time; no spoof detection or validated recognition accuracy.
- No live camera preview or automatic duplicate-profile detection.
- Frequency-based preference prediction; no payment, inventory or cloud
  system.
- Timed liquid pumps only; no actual volume/flow feedback, heating,
  refrigeration or brewing control.
- User interface is implemented in Tkinter but not visually tested on the
  original touchscreen.
- Public library integration requires original project specifications and
  permission.

## References

- [Raspberry Pi camera software documentation](https://www.raspberrypi.com/documentation/accessories/camera-software.html)
- [Picamera2 manual / project](https://github.com/raspberrypi/picamera2)
- [OpenCV LBPH face recognizer documentation](https://docs.opencv.org/4.x/df/d25/classcv_1_1face_1_1LBPHFaceRecognizer.html)
- [GPIO Zero output device documentation](https://gpiozero.readthedocs.io/en/stable/api_output.html)
- [Raspberry Pi GPIO documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)

## Credits and usage

- Original concept: ELabs President and former IoT & Embedded Systems Domain
  member (name to be provided).
- Project type: academic minor project.
- Repository: ELabs IoT & Embedded Systems Domain, KIIT.
- Reference software: independently generated for this repository; review
  and adapt it to the original developer's hardware before publication.

No repository-wide license was specified. Confirm the original developer's
permission and choose an appropriate license before redistribution.

**Learn. Build. Innovate. Share.**
