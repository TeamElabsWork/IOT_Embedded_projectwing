# Sand Rover (ESC + FlySky FS-i6)

A remote-controlled, skid-steer rover for loose sand. The two sides are driven independently: same speed goes straight, different speeds turn. No microcontroller or code is needed.

**Assumed build:** 4 brushed DC gear motors, 2 bidirectional brushed ESCs (one per side), FS-i6 transmitter, FS-iA6B receiver. For brushless motors, use reversible brushless ESCs and three-wire motor connections.

## 1. Parts

| Qty | Part | What to look for |
|---|---|---|
| 1 | FS-i6 + FS-iA6B | 2.4 GHz, 6 channels |
| 2 | Brushed ESC with reverse and BEC | Current rating above the combined stall current of the 2 motors on that side |
| 4 | DC gear motors | 12 V, high torque, about 100–300 RPM |
| 4 | Wheels | Wide, with paddle or deep tread |
| 1 | Battery | 3S LiPo (11.1 V); check that motors and ESCs are rated for it (12.6 V full) |
| 1 | Main switch and inline fuse | Rated for the total expected current |
| 1 | Chassis and enclosure | Light, with a closed electronics box |
| – | Wire, XT60 connectors, heat shrink, LiPo charger, low-voltage alarm | |

## 2. Wiring

```
Battery (+) -- Fuse -- Switch --+--> ESC Left  --> Left motors (2, in parallel)
                                +--> ESC Right --> Right motors (2, in parallel)
Battery (-) --------------------+--> both ESC negatives

ESC Left  signal lead --> Receiver CH1
ESC Right signal lead --> Receiver CH2
```

- **Use only one BEC.** Remove the red (+5 V) pin from one ESC's signal plug and insulate it. Keep signal and ground connected.
- The receiver accepts about 4.0–6.5 V. **Never connect the main battery to it.**
- Keep the fuse close to the battery positive terminal.

## 3. Transmitter setup

### Bind (if not already bound)
1. Fit the bind plug to the receiver's B/VCC port and power the receiver. Its LED flashes.
2. Hold the **BIND KEY** on the FS-i6 while switching it on.
3. When binding completes, power both off and remove the bind plug.

### One-stick driving
1. Hold **OK** to open the menu.
2. Go to **Functions setup > Elevon** and set it to **On**, then hold **CANCEL** to save.

The right stick now controls the rover: up/down drives, left/right turns.

### ESC calibration
Follow your ESC's manual, because the steps differ between models. Calibrate with the wheels off the ground, and make sure it is in **forward/reverse** mode, not forward/brake only.

### Failsafe (do not skip)
1. Go to **Functions setup > Failsafe**.
2. Set CH1 and CH2 with the stick centred, and save.
3. Test it: with the wheels raised, drive slowly and switch off the transmitter. **The motors must stop.**

## 4. First test (wheels off the ground)

Power-up order: **transmitter first, then rover.** Power-down order: **rover first, then transmitter.**

| Symptom | Fix |
|---|---|
| Stick forward, one side runs backward | Swap that side's two motor output wires |
| One motor on a side fights the other | Swap that motor's two wires |
| Stick right, rover turns left | Swap the CH1 and CH2 leads |
| Wheels creep at centre | Adjust trims or recalibrate the ESC |
| Low top speed | Check ESC calibration and **End points** |
| Nothing moves | Check binding, fuse, switch and BEC power |
| Receiver resets under load | Check connections; add a separate 5 V BEC |

## 5. Making it work on sand

- Use **wide wheels** to lower ground pressure and stop sinking.
- Keep it **light** and put the battery low and near the centre.
- Choose torque over speed, and accelerate gently to avoid digging in.
- Skid steering loads motors heavily. Make gentle curves instead of spinning on the spot.
- Seal the box and motor shaft openings against sand. Check ESC and motor temperatures after short runs.

## 6. Safety

- Raise the wheels whenever you work on a powered rover.
- Charge the LiPo with a balance charger and never leave it charging unattended. Do not use a swollen or damaged pack.
- Stop at about 3.5 V per cell under light load.
- Keep water away from the electronics.
