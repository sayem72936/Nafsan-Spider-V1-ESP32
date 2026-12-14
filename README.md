# NAFSAN SPIDER V1 – ESP32 edition: 3D-printed 4-legged walking robot

![NAFSAN SPIDER V1 ESP32](Images/spider_iso.png)

A four-legged spider that walks, turns, crab-walks, waves, dances and avoids obstacles on its own. It moves on **8 SG90 micro servos** (2 per leg) and sees with an **HC-SR04P** ultrasonic sensor (the "eyes" in its head). This edition's brain is an **ESP32 NodeMCU-32S** (USB-C) with a **PCA9685** servo board. You drive it from a phone:

- **Android:** an App Inventor app over Bluetooth.
- **iPhone, iPad, or anything with a browser:** the robot makes its own Wi-Fi hotspot and serves its controller page at **http://192.168.4.1**.

This is the third brain for the same spider, next to the Arduino and BBC micro:bit editions. Legs, hips and servos are unchanged. What's different in the ESP32 edition:

- **The ESP32 deck.** A small printed plate carries the ESP32 (lying pins-up in a cradle, so Dupont wires plug straight onto it) and the PCA9685, which drives all 8 servos. It sits on the same 4 pads as the micro:bit's electronics carrier, 3 mm further forward.
- **Bluetooth and Wi-Fi are built into the ESP32.** There is no module to wire. New programs can also be uploaded **over Wi-Fi**.
- **A passive buzzer** is the voice.
- **The shell's roof slot and rear window are gone.** A **USB-C hole** in the rear of the shell lines up with the ESP32's socket, so you can reprogram it without opening the robot.

![The spider trotting (from the animation)](Images/spider_animation_preview.gif)

**▶ Watch the 3D animation:** [Images/spider_animation.mp4](Images/spider_animation.mp4). It shows
the parts going together, then the trot, spin, crab walk, creep gait, wave, dance, push-ups and auto
avoid. A copy of the robot program drives the legs, so the video moves the way the real robot does.

| Folder | What's inside |
|---|---|
| `STL/` | **The print files: 2 beds for a 200 × 200 mm printer**, laid out in print orientation, plus previews. `STL/single_parts/` has each part on its own for reprints. |
| `Firmware/` | The ESP32 program: the Arduino sketch **`NafsanSpider_ESP32/`**, plus ready-made **`NafsanSpider_ESP32_full.bin`** (first flash, no Arduino IDE needed) and **`NafsanSpider_ESP32.bin`** (Wi-Fi updates). |
| `PhoneApp/` | **`NafsanSpider_Android.aia`** (MIT App Inventor project, Bluetooth) and **`NafsanSpider_WiFi_iPhone.html`** (the Wi-Fi page; the robot serves it itself). `build_app.py` regenerates both. |
| `CAD/` | Parametric source (Python). `spider_generator.py` = the parts, `check_fit.py` = fit and collision tests (`check_fit_report.txt` = latest result), `bed_layouts.py` = print beds, `esp_hw.py` = the ESP32 deck model. |
| `Images/` | Rendered views, bed previews, the 2D design sheet, the wiring diagram, the step-by-step assembly pictures (`guide/`), the phone app screenshot and the 3D animation. |
| `NAFSAN Spider V1 (ESP32) - Build Guide.pdf` | **This guide as a printable PDF.** `CAD/build_guide_pdf.py` rebuilds it. |

---

## 1. How it works

Each leg has two servos:

- **Hip servo** (in the body plate, shaft up) swings the leg forward and back.
- **Knee servo** (on the printed hip part) lifts the leg up and pushes it down.

The 4 legs sit on the diagonals (X layout). All 4 hips are identical, and so are all 4 legs, so you
print 4 of each. It walks in one of two gaits, and you switch between them in the app:

- **Trot:** diagonal legs step together. It is fast.
- **Creep:** one leg at a time. It is slower but steadier.

The ESP32 sends the 8 servo positions 50 times a second to the PCA9685 over I²C. It reads the
HC-SR04P 10 times a second, and it talks to the phone over Bluetooth Classic or Wi-Fi.

| Walking | Inside (shell removed) |
|---|---|
| ![walking](Images/spider_walking.png) | ![inside](Images/spider_inside.png) |

**Main sizes**

- Body plate: 122 × 110 mm.
- Whole robot: about 237 × 217 mm with the legs, and 98 mm tall.
- The body stands 40 mm off the ground, with 19 mm clearance under the battery.
- Each foot can lift up to 42 mm.

### Studs that fit LEGO® bricks: 2 × 4 on top, 2 × 4 underneath

- **On top: 8 studs** (2 × 4), standard 4.8 mm studs on the standard 8 mm brick grid, in the roof, behind the NAFSAN text. The body shell prints roof-down, so the studs stand in a pocket 1.8 mm deep with their tops level with the roof: the roof still prints flat, without supports. Push a 2 × 4 LEGO® brick or plate into the pocket, then build as big as you like on top of it.
- **Underneath: 8 sockets** (2 × 4), under the body plate, below the head. They take the studs of a 2 × 4 brick or plate from below. (Studs pointing down can't print, because the floor lies on the print bed.)
- Eight points hold far better than two, so the mount carries bigger builds: a rider, a sensor holder, a flag, a cargo box, a trailer hitch or your own add-on.
- Too tight or too loose with your bricks? Change `STUD_D` (studs) or `SOCKET_D` (sockets) in `CAD/lego.py` and re-run the generator; the notes at the top of that file say which way to go. `check_fit.py` checks that both spots are flat and solid and that a 2 × 4 brick on them stays clear of everything that moves.

### 2D design sheet

![2D design sheet](Images/spider_2D_design_sheet.png)

## 2. Parts list

| Qty | Part | Notes |
|---|---|---|
| 1 | **ESP32 NodeMCU-32S, USB-C** (38 pins, ESP-32S / WROOM-32 module) | 25.5 × 51.5 mm, pin rows 22.9 mm (0.9") apart. The cradle has 0.4 mm play; check that yours matches before printing. |
| 1 | **PCA9685** 16-channel 12-bit PWM / servo board (Adafruit-style, 62.5 × 25.4 mm) | The servo outputs. Address 0x40: leave the address pads open. |
| 1 | Passive buzzer (module or bare) | The horn and the beeps, on GPIO 25 |
| 4 | **M3 × 8 countersunk** screws | ESP32 deck onto its 4 pads |
| 2 | M2.5 × 6 self-tapping screws | PCA9685 onto the deck's 2 inner posts |
| — | Dupont jumper wires **female–female** (about 15) and a USB-C **data** cable | |
| 8 | SG90 micro servo (9 g), each with its single-arm horn and screws | MG90S (metal gears) is a drop-in upgrade, recommended for the 4 hips |
| 1 | **HC-SR04P** ultrasonic sensor (3.3–5 V version, or RCWL-1601) | The eyes. Same size as the HC-SR04. Do not use the 5 V-only HC-SR04: its echo would put 5 V on an ESP32 pin. |
| 1 | 2 × 18650 battery holder + 2 × 18650 cells | 7.4 V |
| 1 | 5 V buck converter, **3 A or more** (MP1584EN 3 A mini, a 5 V 3 A UBEC, or an XL4015) | Turns 7.4 V into 5 V for the servos and the ESP32. **Never** connect 7.4 V straight to a board. |
| 1 | KCD1 mini rocker switch (cut-out 19 × 13 mm) | In the roof |
| 1 | 470–1000 µF / 10 V capacitor | Across the buck output, stops resets when all servos move |
| 4 | M3 × 10 screws | Shell to plate (from below, they cut their own thread) |
| 16 + 8 | M2 self-tapping ear screws + horn screws | Included with the servos |
| 2 | Velcro straps, 16 mm wide, ~20 cm | Battery holder |
| — | Double-sided foam tape, thin hook-up wire | |

## 3. Printing

Two jobs. Both files are in `STL/`, laid out for a **200 × 200 mm bed** (each layout fits inside 190 × 190 mm), every part in its print orientation:

| File | On the bed | Supports |
|---|---|---|
| `NAFSAN_SPIDER_BED_1_plate_deck_2legs.stl` | Body plate + **ESP32 deck** + 2 legs | none |
| `NAFSAN_SPIDER_BED_2_shell_4hips_2legs.stl` | Body shell (roof down) + 4 hips + 2 legs | none |

| Bed 1 | Bed 2 |
|---|---|
| ![bed 1](Images/bed_1_layout.png) | ![bed 2](Images/bed_2_layout.png) |

**Settings:** PLA or PETG, 0.2 mm layers, 3 walls, 25 % infill (use 40 % for the legs and hips if
your slicer allows per-object settings). No supports, no brim needed.

- The horn pockets are on the bed side of the hips and legs. Turn on elephant-foot compensation so the pockets keep their size.
- The roof lettering is on the first layer of bed 2. Level the bed well.

## 4. Measure first (2 minutes with calipers)

SG90 servos and horns differ slightly between makers. If yours differ, change the number at the top
of `CAD/spider_generator.py` and run the scripts again (section 10).

| Parameter | Default | What it is |
|---|---|---|
| `SV_L`, `SV_W` | 22.8, 12.2 | Servo case length and width |
| `FL_Z` | 15.9 | Case bottom to the underside of the mounting ears |
| `FL_HOLE` | 27.8 | Distance between the 2 ear screw holes |
| `HORN_ARM` | 15.0 | Horn centre to the centre of the rounded arm tip |
| `HORN_FIT`, `SV_FIT` | 0.2, 0.3 | Clearances. Raise them if the horn or the servo is too tight. |

Quick test: print one hip first (5 g). Press a horn into its pocket and drop a servo in. If both fit,
print everything.

## 5. Wiring

![Wiring diagram](Images/spider_wiring_diagram.png)

For a sharp version, open `Images/spider_wiring_diagram.svg` (made by `CAD/spider_wiring.py`).

The ESP32 is drawn as you see it in the robot: from below, pins up, with each pin's name next to it.

**Power**

```
 BATTERY + ──► roof SWITCH ──► BUCK IN+        BUCK OUT+ (5.0 V) ──► PCA9685 V+ terminal
 BATTERY – ─────────────────► BUCK IN–        BUCK OUT– ─────────► PCA9685 – terminal
                                              + 470–1000 µF capacitor across OUT+ / OUT–
 PCA9685 left header V+ ──► ESP32 5V pin
```

- **Set the buck to 5.0 V with a multimeter BEFORE you connect it.**
- The V+ terminal feeds the 8 servo headers. The jumper from the left header's V+ feeds the ESP32.

**Signals**

| From | To | Note |
|---|---|---|
| ESP32 **GPIO 21 / GPIO 22** | PCA9685 **SDA / SCL** (right header) | I²C |
| ESP32 **3V3 / GND** | PCA9685 **VCC / GND** (right header) | Logic power for the PCA9685 |
| Front-left **hip** / **knee** servo | PCA9685 **0** / **1** (= S1 / S2) | Servo plugs: brown on GND (board edge), red on V+, orange on PWM |
| Front-right hip / knee | 2 / 3 (S3 / S4) | |
| Rear-left hip / knee | 4 / 5 (S5 / S6) | |
| Rear-right hip / knee | 6 / 7 (S7 / S8) | |
| HC-SR04P **TRIG / ECHO** | **GPIO 26 / GPIO 27** | |
| HC-SR04P **VCC / GND** | PCA9685 left header **VCC / GND** (= 3.3 V) | 3.3 V, never V+ |
| Buzzer **+ / −** | **GPIO 25** / GND | |

Label each servo cable (FL-H, FL-K …) before you build the legs. It saves a lot of guessing.

## 6. Assembly

**Tools:** small Phillips screwdriver, soldering iron (switch and buck wires only), side cutters, multimeter.

### Which part goes where

| Part | Where it goes | Fixed with |
|---|---|---|
| Body plate (printed) | The base. Hip servos, ESP32 deck and shell sit on top, battery and buck underneath. | — |
| 4 × SG90 hip servo | In the 4 corner windows of the plate, shaft up and at the outer end | 2 ear screws each |
| 2 × 18650 holder | Under the middle of the plate, cells facing down | 2 velcro straps through the 4 slots |
| Buck converter | Under the plate, right-hand side next to the battery | Foam tape |
| ESP32 deck (printed) + ESP32 + PCA9685 | On the 4 raised pads, ESP32 USB-C end at the **rear** | 4 × M3 × 8 countersunk |
| Buzzer | On the plate, beside the deck | Foam tape |
| 4 hip parts (printed) | On the hip servo shafts, pointing out along the diagonals | The horn screw |
| 4 × SG90 knee servo | In the hip parts, shaft at the outer end | 2 ear screws each |
| 4 legs (printed) | On the knee servo shafts, from the outside | The horn screw |
| HC-SR04P | Slides into the head of the shell, eyes forward | Held by the grooves and the plate |
| Body shell (printed) | Over everything, head at the front | 4 × M3 × 10 from below |

![Which part goes where](Images/guide/guide_00_parts_map.png)

### Step 1: Hip servos into the plate

![Step 1: hip servos](Images/guide/guide_01_hip_servos.png)

Push each hip servo into its window from the top, shaft up and at the **outer** end (towards the
corner). The ears rest on the plate. Fix each one with its 2 ear screws, then push the cable down
and back up through the oval hole just inside the window.

### Step 2: Battery and buck converter

![Step 2: battery and buck converter](Images/guide/guide_02_battery_buck.png)

The battery holder goes underneath the plate, in the middle, cells facing down so you can change
them. Hold it with 2 velcro straps through the 4 slots.

**Set the buck converter to 5.0 V before you connect anything to it.** Then stick it with foam tape
on the right-hand side, next to the battery. Battery and power wires go up through the rear oval hole.

### Step 3: The ESP32 deck

![Step 3: board](Images/guide/guide_03_board.png)

The pads lift the deck clear of the hip servo tops. The ESP32's USB-C end points to the **rear**.

1. Put the empty **ESP32 deck** on its 4 pads. Screw it down with 4 × M3 × 8 countersunk screws. Two of them sit inside the PCA9685's hollow outer posts and one sits under the ESP32's USB end, so do this **before** the boards go on.
2. Put a strip of foam tape on each of the cradle's 2 ledges. Press the **ESP32** in **pins up** (its metal module facing down), with the USB-C socket at the cradle's open end.
3. Screw the **PCA9685** onto its posts with 2 × M2.5 self-tapping screws in the inner posts.
4. Add the short jumpers (wiring section):
   - Buck OUT+ / OUT− go to the PCA9685's blue **V+ / −** terminal.
   - PCA9685 left header **V+** goes to the ESP32 **5V** pin.
   - ESP32 **21 / 22 / GND / 3V3** go to the PCA9685 **SDA / SCL / GND / VCC**.

### Step 4: Knee servos into the hip parts

![Step 4: knee servos](Images/guide/guide_04_knee_servos.png)

Lower each knee servo into a hip part from above. The ears go on the two uprights, and the shaft is
at the outer end, on the flat (ear) side. Fix it with the 2 ear screws, and make all 4 the same.

### Step 5: Wire, flash, centre the servos

![Step 5: wiring](Images/guide/guide_05_wiring.png)

1. **Wire everything** as in section 5. Plug the 8 servos into PCA9685 outputs 0–7 (orange on **PWM**, brown on **GND** at the board edge):
   - front-left hip S1, knee S2
   - front-right hip S3, knee S4
   - rear-left hip S5, knee S6
   - rear-right hip S7, knee S8

   Do not fit the hips and legs yet.
2. **Flash the program** (section 7), then switch on. All 8 servos go to their neutral position
   (90°), the spider chirps twice and the ESP32's blue LED blinks every 2 s. Leave it switched on
   for steps 6 and 7.

### Step 6: Fit the hips

![Step 6: hips](Images/guide/guide_06_hips.png)

Press a horn into the pocket under each hip part. Push it onto the hip servo's shaft so the hip
points **straight out along the diagonal**. Turn the horn one spline tooth at a time until it is as
close as possible, then fix it with the horn screw.

### Step 7: Fit the legs

![Step 7: legs](Images/guide/guide_07_legs.png)

Press a horn into each leg's pocket. Push it onto the knee servo's shaft so the first section of the
leg points **outward and a little up**, with the foot straight down. Fix it with the horn screw from
the outside. Check that all 4 feet are at the same height.

### Step 8: HC-SR04P into the head

![Step 8: head](Images/guide/guide_08_head.png)

1. Press the switch into the front of the roof.
2. Turn the shell upside down and slide the HC-SR04P into the head: pins up (towards the roof), eyes
   forward, board edges in the two grooves, until it stops. The plate holds it once the shell is on.
3. Run its 4 jumper wires: TRIG → GPIO 26, ECHO → GPIO 27, VCC / GND → the PCA9685 left header VCC / GND.

### Step 9: Shell on

![Step 9: shell](Images/guide/guide_09_shell.png)

1. Wire the switch (section 5).
2. Lower the shell onto the plate with the head at the front. The servo cables go through the 4
   corner notches.
3. Fix the shell with 4 × M3 × 10 from below.

The **USB-C hole** in the rear of the shell lines up with the ESP32's socket, so you can flash it
without taking the shell off. Later updates can also go over Wi-Fi.

![Finished robot](Images/guide/guide_10_finished.png)

**Finally, trim the servos** (section 8) so it stands level.

## 7. The ESP32 program

**Option A – flash the ready-made file (no Arduino IDE needed):**

1. Plug the ESP32 into the computer with a USB-C **data** cable. If no serial port appears, install the CP210x or CH340 USB driver (whichever chip your board has).
2. Open the Espressif web flasher **https://espressif.github.io/esptool-js/** in Chrome or Edge. Set the baud rate to 460800, click **Connect** and pick the port.
3. Add **`Firmware/NafsanSpider_ESP32_full.bin`** at flash address **0x0**, then click **Program**. If it can't connect, hold the board's **BOOT** button while it starts.
4. Press **EN** (reset). The blue LED on the ESP32 blinks briefly every 2 seconds: the robot is waiting for a phone.

**Option B – Arduino IDE (to change the program):**

1. Install the **esp32 by Espressif Systems** board package (version 3.x) in the Boards Manager.
2. Open `Firmware/NafsanSpider_ESP32/NafsanSpider_ESP32.ino`. `nafsan_esp32.h` comes with it.
3. Choose these settings, then **Upload**. No extra libraries are needed.
   - Board: **ESP32 Dev Module**
   - Partition Scheme: **Minimal SPIFFS (1.9MB APP with OTA/190KB SPIFFS)**
4. The settings are at the top of the sketch: `TRIM` (servo trims, section 8), `DIR` (flip a 1 to -1 if a servo turns the wrong way), and `STRIDE`, `LIFT`, `AVOID_CM` (gait and behaviour tuning).

**Updates over Wi-Fi (no cable):**

1. Join the robot's Wi-Fi (phone apps section) and open **http://192.168.4.1/update**.
2. Pick **`NafsanSpider_ESP32.bin`** (the small file, not `_full`).
3. To make your own, use Arduino IDE **Sketch → Export Compiled Binary**.

**Names:** the robot calls itself **NAFSAN-SPIDER-xxxx** on Bluetooth and on Wi-Fi. xxxx comes from the ESP32's own chip number, so a class full of robots never mixes them up. The Wi-Fi password is **nafsan123**. The serial monitor (115200 baud) prints both names at start-up and accepts the same commands.

**Blue LED on the ESP32:**

- Short blink every 2 s: waiting.
- Steady: a phone is connected.
- Double blink: auto mode.
- Fast blink: a show is running.

**Behaviour**

- **Manual:** hold a direction in the app. The spider walks while you hold and stops when you let go.
- **Auto avoid:** it walks forward. If something is closer than 20 cm, it backs off, turns a random way and carries on.
- **Failsafe:** the apps repeat the held button every 200 ms. If the phone goes silent or disconnects, the spider stops within 0.7 s.
- **Telemetry:** the app shows the distance the eyes see.
- **Buzzer:** chirps at start-up, beeps when something is close, and the horn (V).
- **Joint limits:** hips ±40°, knees –40° … +35°. `check_fit.py` tests this whole range for collisions.

**Commands** (one letter per line, the same over Bluetooth, Wi-Fi and USB serial). Any Android "Bluetooth serial terminal" app can send them too.

| Key | Action | Key | Action |
|---|---|---|---|
| F B L R S | forward, back, turn left, turn right, stop | G I H J | curves: fwd-left, fwd-right, back-left, back-right |
| Y T | crab walk left / right | 0–9, q | speed slow … fast |
| U u | body higher / lower | K k | trot gait / creep gait |
| P O | stand / sit down | W E Z | wave hello / dance / push-ups |
| A M | auto-avoid / manual | V v | horn on / off |
| C | calibrate: every servo to 90° | D | stop everything |

## 8. Trimming (after assembly)

Tap **CALIBRATE** in the app (or send **C**). Every servo goes to 90°. Look at the robot:

- Each hip should point straight out along its diagonal.
- Each foot should point straight down, with all 4 feet on the floor and the body level.

A spline tooth is about 17°, so some joints will be a few degrees off. Correct them in `TRIM` at the
top of the sketch. The value is in degrees, in the order FL-hip, FL-knee, FR-hip, FR-knee, RL-hip,
RL-knee, RR-hip, RR-knee. Upload the sketch again (USB or Wi-Fi).

If a joint moves the wrong way (a leg lifts when it should push), flip its `DIR` value from `1` to
`-1`. With SG90s mounted as described, all 8 are normally `1`.

## 9. Phone apps

![Phone app](Images/phone_app.png)

**Android – App Inventor app over Bluetooth (`PhoneApp/NafsanSpider_Android.aia`)**

1. Open **https://ai2.appinventor.mit.edu**, sign in and choose **Projects → Import project (.aia) from my computer**.
2. Then **Build → Android App (.apk)** and install it on the phone. To try it straight away instead, use the **MIT AI2 Companion** app with **Connect → AI Companion**.
3. Pair the phone with **NAFSAN-SPIDER-xxxx** once, in the phone's Bluetooth settings.
4. Open the app, tap **CONNECT** and pick the robot. Allow "Nearby devices" when asked.

**iPhone / iPad (and any phone, tablet or laptop) – Wi-Fi**

iPhones can't use the ESP32's Bluetooth Classic, so the robot also makes its own Wi-Fi hotspot.

1. Switch the robot on. In the phone's Wi-Fi settings, join **NAFSAN-SPIDER-xxxx** (password **nafsan123**). Stay connected even if the phone says "No internet".
2. Open **http://192.168.4.1** in Safari or Chrome. The controller page loads from the robot itself, so nothing needs installing.
3. **Share → Add to Home Screen** makes it open like an app.

`PhoneApp/NafsanSpider_WiFi_iPhone.html` is a copy of that page.

Both apps have:

- **D-pad:** forward, back, turn left / right and 4 curves. Hold to walk.
- **Crab buttons:** walk sideways.
- **Speed slider** (1–10).
- **Actions:** STAND, SIT, WAVE, DANCE, PUSH-UPS, HORN (hold).
- **Modes:** MANUAL, AUTO AVOID, GAIT (trot / creep), BODY ▼ / ▲, CALIBRATE.
- **Live readout** of the distance the eyes see.

## 10. Changing the design

```
cd CAD
pip install manifold3d numpy pillow
python spider_generator.py     # parts + pictures (CAD/build, Images)
python check_fit.py            # must end with "ALL CHECKS PASSED"
python bed_layouts.py          # print beds -> STL/
python design_sheet.py         # 2D design sheet -> Images/
python animate.py              # 3D animation -> Images/spider_animation.mp4 (needs ffmpeg)
python spider_wiring.py        # wiring diagram -> Images/
python assembly_guide.py       # step-by-step pictures -> Images/guide/
python build_guide_pdf.py      # this README -> the Build Guide PDF (needs Chrome or Edge)
python ../PhoneApp/build_app.py               # phone app
python ../../Common/build_firmware.py "Nafsan Spider robot V1 (ESP32)"   # .bin files (needs arduino-cli + the esp32 core)
```

`check_fit.py` runs 60 checks, and all of them pass (see `CAD/check_fit_report.txt`):

- Every printed part is one solid piece.
- Every servo and horn fits its pocket.
- The shell screw posts line up with the plate holes, and the HC-SR04P is held in the head.
- Nothing clashes in the assembled robot. This includes the ESP32 deck, the Dupont and servo plugs
  (at least 1 mm from the shell).
- A USB-C plug reaches the ESP32 through the rear hole.
- Each leg moves through its whole firmware range without hitting anything.
- All 4 feet touch the ground.

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| Nothing happens at power-on | Check that the buck converter gives 5.0 V and is wired to the PCA9685's V+ terminal the right way round. Then check the jumper from the PCA9685 left header V+ to the ESP32 5V pin. The ESP32's red power LED must be on. |
| The serial monitor says "PCA9685 not found" | Check the 4 I²C jumpers: SDA → 21, SCL → 22, VCC → 3V3, GND → GND. Leave the PCA9685's address pads open (0x40). |
| The computer doesn't see the ESP32 | Use a USB-C **data** cable (not charge-only) and install the CP210x / CH340 driver. To upload, hold **BOOT** while the upload starts. |
| Android can't find the robot | Pair it first in the phone's Bluetooth settings (NAFSAN-SPIDER-xxxx). Turn the robot off and on, and make sure no other phone is connected to it. |
| iPhone: the page doesn't load | Check that the phone is still on the NAFSAN-SPIDER Wi-Fi (it may jump back to your home Wi-Fi). Type **http://** in front of 192.168.4.1. Turn off mobile data, or iOS's "Private Relay", if it keeps trying the internet. |
| The ESP32 resets when the servos or motors move | The buck converter is too weak or set too low. Use the size in the parts list, set to 5.0 V, and charge the cells. Don't run it from USB power alone. |
| Eyes always read "--" | HC-SR04P TRIG on GPIO 26, ECHO on GPIO 27, VCC on 3.3 V. A 5 V-only HC-SR04 does not work at 3.3 V. |
| Servos twitch when the legs move | The servos need the buck's 5 V (3 A+) and the capacitor. Charge the cells. Check the V+ terminal screws are tight. |
| Walks in circles / a leg drags | Check the trims (section 8). All 4 feet must touch the floor in calibrate pose. |
| Slips on smooth floors | Add rubber tips to the feet. Use the creep gait and a slower speed. |

## Licence

© 2026 NAFSAN ROBOTICS. Everything here (3D designs, pictures, video, this guide and all the code) is
licensed **CC BY-NC-SA 4.0: non-commercial use only**. You may build, change and share it for
personal, school and club use, as long as you credit NAFSAN ROBOTICS and share your changes the same
way. Selling parts, kits, robots or files, or using the code or designs commercially, needs written
permission. See [LICENSE](LICENSE).

ESP32 is a trademark of Espressif Systems (Shanghai) Co., Ltd. NAFSAN ROBOTICS is not connected with or endorsed by Espressif. App Inventor is a project of MIT. LEGO® is a trademark of the LEGO Group, which does not sponsor or endorse this project.
