# PikaReader4Pi HAT — v2.5

A 2-layer Raspberry Pi 4B HAT (65 × 56.5 mm, standard HAT outline, four M2.5 holes). It breaks the Pi's GPIO out to right-angle JST-XH connectors, and it now carries the GPS and real-time clock that previously needed two extra boards.

**Changes in v2.5**
- **J2 (LCD) is now a true 5 V I2C port.** A two-transistor level shifter sits between the Pi's I2C bus and J2: Q1/Q2 (BSS138, SOT-23) with 10 kΩ pull-ups to 5 V (R6/R7) on the LCD side. This is the same circuit as NXP's AN10441 and the Adafruit 757 converter. The LCD's I2C backpack can keep its own 5 V pull-up resistors, so it no longer needs modifying and no inline shifter is needed. The Pi, the RTC and J3 (INA237) stay on a 3.3 V bus. See **Power and signal notes**.
- To make room, the GPS fix LED (R3/D1) moved down beside the GPS module's FIX pin (U3 pin 5). Its **FIX** label is still to the right of the LED.
- The Pi's SDA/SCL lines from the header to J3 and the RTC were re-routed, and the router now uses short via hops instead of long detours. Several other traces on the left half moved as a result. Every connector pinout is unchanged.
- Parts added: Q1, Q2 (onsemi BSS138) and R6, R7 (10 kΩ 0805). About $0.48 per board.

**Changes in v2.4**
- **BT1 (CR1220 holder) moved and turned around so the cell can be changed.** Its open end used to face J7, and the JST housing was only about 2.5 mm away, so a cell couldn't slide in or out. BT1 now sits to the right of the GPS module with its open end facing the 40-pin header. The cell slides out upward. For about 13 mm in front of the opening (more than the 12.5 mm cell) there are only traces and silkscreen; the nearest tall part in that direction is the 40-pin header, about 23 mm away. On its way out the cell passes the side of the GPS module with about 0.35 mm to spare.
- To make room, J12 (u.FL) moved to just below the GPS module's antenna pin, R2 moved up near R4/R5, and J5/J6's silkscreen labels were nudged. The buzzer, fan and some reader traces were re-routed; a few reader traces now run along the right edge under the J4–J6 housings. The parts list is unchanged.
- Silkscreen: the **BT1 CR1220** label is centred above the cell, clear of J6, and the board name (**PikaReader4Pi / HAT v2.4**, two lines) moved to the open area right of the RTC.
- Silkscreen: added reference labels for **R2, C2, C3 and C5**, and **5V / GND** labels beside J10's two pads (with "J10" above them). "U3 GPS" shifted right to make room for C2's label. The GPS **FIX** LED label moved to the right of D1, away from J2. To keep vias out from under the new FIX label, D1's ground via moved below the LED and the GPS_FIX and SDA traces shifted slightly.

**Changes in v2.3**
- **J3 (INA237 voltmeter) is now powered from 3.3 V** (the Pi's 3.3 V rail, the same one that feeds the GPS and RTC) instead of 5 V. The INA237 breakout's I2C pull-ups go to whatever powers it, so at 3.3 V they match the Pi's logic. J2 (LCD) stays at 5 V.
- Silkscreen: the connectors are now labelled **J2 LCD** and **J3 INA237**, with **SDA / SCL / power / GND** next to each pin. The table on the underside says which voltage each connector supplies.
- To make room for the labels, the RTC (U4) moved down 2.1 mm, its capacitor C5 moved to the left of U4, and R3/D1 (GPS fix LED) shifted slightly. The affected traces were re-routed. The parts list is unchanged.

**Changes in v2.2**
- J7's RX and TX pins are swapped so that **J7 and J8 have the same pinout**: 1 = Pi RX (reader TX), 2 = Pi TX (reader RX), 3 = 5 V, 4 = GND, 5 = EN. One reader harness now fits either connector. The UART5 traces were re-routed and J7's silkscreen labels changed; nothing else on the board moved, and the parts list is unchanged.

**Changes in v2.1**
- J7 and J8 (UART readers) are now **5-pin** JST-XH. Pins 1–4 are unchanged (RX/TX/5V/GND); **pin 5 is a reader ENABLE line**:
  - J8 pin 5 ← GPIO5 (Pi pin 29) through 1 kΩ R4
  - J7 pin 5 ← GPIO6 (Pi pin 31) through 1 kΩ R5
- J11 moved 2.2 mm right to make room. J5 (fan) and R2 moved up 1.5 mm.
- Added a "Reader harness notes" section below, including TSL 3417 wiring from TSL's 3n1x hardware guide (Rev 01.00, November 2025).
- The parts list and Pi setup are now broken down by feature, with build recipes, including stacking an Adafruit Ultimate GPS HAT you already have (see **Build options**).

**Changes in v2.0 (from v1.2)**
- The Adafruit Ultimate GPS HAT and the DS3231 RTC are built into this board, so nothing stacks on top any more:
  - CDTop **PA1616D** GPS module (the one Adafruit's GPS HAT uses), with a fix LED and a u.FL connector for an external antenna
  - **DS3231SN** RTC
  - one CR1220 coin cell that backs up both the GPS and the RTC
- J1 goes back to a normal 2×20 female socket (no stacking header needed).
- The bottom layer is now a solid **ground plane**.
- The connection table moved to the **underside** of the board, under the GPS module.
- C1 moved to the bottom-left corner next to J9, and J10 moved up a little.
- R2 (fan PWM) is now a 0 Ω 0805 part next to J5.

## Files

| File | Use |
|---|---|
| `PikaReader4Pi_HAT_v2.5_gerbers.zip` | **Upload this to oshpark.com.** Protel-named Gerbers + Excellon drill. Includes the filled ground plane, plus a top paste layer (`.GTP`) if you want a stencil |
| `PikaReader4Pi_HAT.kicad_pcb` | KiCad 7/8 board. The ground plane is defined as a zone but saved **unfilled**: press **B** (Fill All Zones) after opening it, and before exporting or uploading this file instead of the Gerbers |
| `PikaReader4Pi_HAT.kicad_sch` / `.kicad_pro` | KiCad schematic and project (footprints are linked to the schematic symbols) |
| `generator/` | Python scripts that produced the board: `design.py` (parts, placement, fixed routes), `route.py` (signal router), `plane.py` (ground plane), plus the rule checks |
| `preview_top.png`, `preview_bottom.png` | Renders made from the Gerber files |
| `PikaReader4Pi_HAT_v2.5_assembly_package.zip` | **For an assembly service** (Sierra Circuits, PCB Unlimited, etc.): Gerbers, plus a BOM with part numbers, pick-and-place (centroid) file, assembly drawing (PDF) and fab/assembly notes for each of two builds, `full` and `with-Adafruit-GPS-HAT`. Made by `generator/export_assembly.py` |

## Connector pinout (pin 1 = square pad)

"Pin n" means the Raspberry Pi's **physical** header pin.

| Ref | Function | XH pin 1 | XH pin 2 | XH pin 3 | XH pin 4 | XH pin 5 |
|---|---|---|---|---|---|---|
| J2 | I2C LCD (5 V, 5 V logic) | SDA, 5 V level (pin 3 via Q1) | SCL, 5 V level (pin 5 via Q2) | **+5V** | GND | — |
| J3 | INA237 voltmeter (3.3 V) | SDA (pin 3) | SCL (pin 5) | **+3.3V** (Pi pin 17) | GND | — |
| J4 | Start button + Reading LED | pin 40 (GPIO21) | GND | pin 36 (GPIO16) via R1 | GND | — |
| J5 | 5 V PWM fan (Noctua NF-A6x25 5V PWM) | +5V | GND | pin 12 (GPIO18/PWM0) via R2 | — | — |
| J6 | Trigger button | pin 38 (GPIO20) | GND | — | — | — |
| J7 | UART reader, UART5 / ttyAMA5 | pin 33 (GPIO13, Pi RXD5) | pin 32 (GPIO12, Pi TXD5) | +5V | GND | **EN**: pin 31 (GPIO6) via 1 kΩ R5 |
| J8 | UART reader, UART4 / ttyAMA4 | pin 21 (GPIO9, Pi RXD4) | pin 24 (GPIO8, Pi TXD4) | +5V | GND | **EN**: pin 29 (GPIO5) via 1 kΩ R4 |
| J9 | 5 V power input | +5V | GND | — | — | — |
| J10 | Optional heavy power input (18 AWG wire pads) | +5V (square) | GND | — | — | — |
| J11 | Active piezo buzzer | pin 35 (GPIO19) | GND | — | — | — |
| J12 | u.FL: external active GPS antenna | — | — | — | — | — |

Connector edges (wire entry):
- J2 and J3 face the **left** edge.
- J4, J6 and J5 face the **right** edge. On these three, pin 1 is the **lowest** pin of each connector (marked with a triangle).
- J9, J8, J7 and J11 face the **bottom** edge, with pin 1 on the left.

**On-board GPS/RTC pin use:**

| Pi pin | Used for |
|---|---|
| 7 (GPIO4) | GPS PPS |
| 8 (GPIO14, TXD0) | to GPS RX |
| 10 (GPIO15, RXD0) | from GPS TX |
| 17 | 3.3 V for the GPS, the RTC and J3 (INA237) |
| 3/5 | I2C bus: J3 and the RTC (0x68) directly, J2 through the Q1/Q2 level shifter |
| 29 (GPIO5) | J8 reader EN (via R4) |
| 31 (GPIO6) | J7 reader EN (via R5) |

The RTC's 0x68 doesn't clash with the INA237 (0x40–0x4F) or a typical I2C LCD backpack (0x20–0x27 / 0x38–0x3F).

J7 and J8 use the same pin order, so one reader harness fits either connector: the reader's **TX goes to XH pin 1** (Pi RX) and the reader's **RX goes to XH pin 2** (Pi TX). The RX/TX silkscreen labels are from the Pi's side.

## Reader harness notes (J7 / J8)

Pin 5 (EN) is a plain 3.3 V GPIO output through a 1 kΩ resistor. The reader's driver can set it high or low. Or the harness can leave cavity 5 empty and handle the reader's enable pin itself, for example by tying it to the level that keeps the reader running. Use 5-pin XHP-5 housings on these two connectors.

**What the EN line does at boot:** until something configures them, GPIO5 and GPIO6 are inputs with the Pi's weak **pull-up** (GPIO0–8 default high; GPIO9–27 default low). So EN sits weakly high from power-on until your driver takes over. To pin the level early in boot without a driver, add one of these to `config.txt`:
```
gpio=5,6=op,dh     # drive both EN lines high at boot
gpio=5,6=op,dl     # drive both EN lines low at boot
```
From user space: `pinctrl set 5 op dh` / `pinctrl set 5 op dl` (or `gpioset` from libgpiod).

Some readers, the TSL 3417 among them, treat a floating enable as **off**, so the weak boot pull-up isn't guaranteed to turn them on. If the reader's enable is wired to XH pin 5 and the driver doesn't set the pin, drive that GPIO high at boot: `gpio=5=op,dh` for J8 or `gpio=6=op,dh` for J7.

| Reader | Enable pin on the reader | Harness |
|---|---|---|
| ThingMagic **M6e** (full-size, 15-pin) | SHUTDOWN: pull **low** to run | Either wire SHUTDOWN to EN and have the driver drive it **low** (the boot pull-up keeps the module shut down until then), or tie SHUTDOWN to GND in the harness and leave EN empty. Connect **both** of the module's 5 V and GND pins. Leave RESET open. Peak current is ~1.4–1.5 A at full RF power. |
| ThingMagic **M6e-Nano** | ENABLE: high or unconnected = run | Wire to EN (driver drives low to power down), or leave open. Its UART is 3.3 V, which matches the Pi. |
| ThingMagic **M7e-Hecto** | EN: can be left unconnected | Wire to EN (driver drives low to power down), or leave open. Check the M7e datasheet for EN polarity before driving it. |
| TSL **3417** | ENABLE (module pin 5): active **high**. Above 2 V runs; GND or floating shuts it down (under 3.5 µA). Tolerant to 15 V, and a 3.3 V GPIO is enough to drive it | **Always on:** tie module pin 5 to its +VDCIN pins (1–4) in the harness and leave XH pin 5 empty. **Driver-controlled:** wire module pin 5 to XH pin 5 and drive the GPIO high to run. Don't do both, or 5 V feeds back into the Pi pin. Leaving the enable unconnected keeps the module **off**. Full wiring is below. |
| Chafon **MU914** | No public datasheet found | Confirm the UART is **3.3 V TTL**, not RS-232, before connecting. RS-232 levels would damage the Pi without a level shifter. |

### TSL 3417 harness wiring

The module has an 18-pin, 0.5 mm FPC connector (Molex 503480-1800; TSL lists Molex 0151660183 or 0152660183 flex cables), so the harness needs an FPC breakout between the flex cable and the JST-XH plug.

| TSL module pin | Signal | Connect to |
|---|---|---|
| 1–4 | +VDCIN (5–15 V) | XH pin 3 (+5 V) |
| 5 | ENABLE | Module pins 1–4 (always on), **or** XH pin 5 (driver-controlled) |
| 8 | USART1_TX (from module) | XH pin 1 (Pi RX) |
| 9 | USART1_RX (to module) | XH pin 2 (Pi TX) |
| 14 | Internal use only | **GND**. TSL says this pin must be grounded |
| 15–18 | GND | XH pin 4 (GND) |
| 6, 7, 10, 11 | I2C, USB | Leave unconnected |
| 12, 13 | Inventory stop / start | Leave unconnected if the module's bootloader is v1.18 or later (they have internal pull-ups). Older bootloaders need 10 kΩ pull-ups to 3.3 V, which this connector can't supply |

- The UART is 3.3 V TTL (5 V tolerant), 921600 baud 8N1 by default.
- The module draws up to 2.0 A from +VDCIN (the figure varies with supply voltage), so allow about 10 W per reader at 5 V. See **Power and signal notes**.
- The guide's absolute-maximum table numbers ENABLE as pin 4 and VDCIN as pins 1–3. Its pin table, colour coding and text all say VDCIN is 1–4 and ENABLE is 5, so pin 5 is almost certainly right, but confirm with TSL before building a batch of harnesses.

The 1 kΩ resistors protect the GPIOs from a mis-wired harness. They aren't level shifters: if a reader's enable pin is pulled up to 5 V internally, about 1 mA flows into the Pi pin's protection diode. That won't damage it quickly, but avoid it as a permanent arrangement.

## Build options

Each feature on this board is independent. Leave a feature's parts off and everything else works the same: the copper is all there, so unfitted pads just sit unused. The only part two features share is BT1, the coin-cell holder. Fit it if you fit the RTC, the GPS, or both.

### What each feature needs

| Feature | Parts on this board | Pi pins it uses | Pi OS setup |
|---|---|---|---|
| **Base** (always) | J1, J9 (or J10), C1 optional | 2/4 (5 V in), GND | — |
| I2C LCD | J2, Q1, Q2, R6, R7 | 3, 5 (I2C), 17 (3.3 V, shifter gates), 5 V | `dtparam=i2c_arm=on` |
| INA237 voltmeter | J3 | 3, 5 (I2C), 17 (3.3 V) | `dtparam=i2c_arm=on` |
| Start button + Reading LED | J4, R1 | 40 (GPIO21), 36 (GPIO16) | — |
| PWM fan | J5, R2 | 12 (GPIO18), 5 V | `dtoverlay=pwm-gpio-fan,fan_gpio=18` |
| Trigger button | J6 | 38 (GPIO20) | — |
| Buzzer | J11 | 35 (GPIO19) | — |
| UART reader 1 (ttyAMA4) | J8; R4 only if you use EN | 21, 24 (UART4), 29 (GPIO5, EN), 5 V | `dtoverlay=uart4` |
| UART reader 2 (ttyAMA5) | J7; R5 only if you use EN | 32, 33 (UART5), 31 (GPIO6, EN), 5 V | `dtoverlay=uart5` |
| Real-time clock | U4, C5, BT1 + CR1220 cell | 3, 5 (I2C, address 0x68), 17 (3.3 V) | `dtoverlay=i2c-rtc,ds3231` |
| GPS | U3, C2, C3, R3, D1, BT1 + CR1220 cell; J12 only for an external antenna | 8, 10 (UART0), 7 (GPIO4, PPS), 17 (3.3 V) | `disable-bt`, `pps-gpio`, serial console off (see Pi OS config) |

Without R4 or R5, pin 5 of that reader connector is simply unconnected.

### Common builds

**Full build.** Everything in the parts list below. The assembly package's `full` folder is this build.

**Using an Adafruit Ultimate GPS HAT you already have (#2324).** Stack it on top of this board and leave the on-board GPS parts off:
- Skip U3, C2, C3, R3, D1 and J12. **Never fit U3 with the GPS HAT on top**: both would drive the Pi's RX pin and the PPS line.
- Keep the RTC: U4, C5, BT1 and a CR1220 cell. The GPS HAT has its own coin cell for the GPS.
- Fit J1 as a **stacking header** (Adafruit #2223: 8.5 mm socket, 10 mm pins) instead of the plain socket. It goes on the bottom as usual, and its long pins come up through the board for the GPS HAT to plug onto.
- The GPS HAT then sits about 8.5 mm above this board. The right-angle XH connectors (6.1 mm), BT1 (3.2 mm), U4 and R1 all fit under it. **C1 doesn't**: leave it off, or use a can no more than 6 mm tall. If you use J10, solder the wires from the top and bend them flat.
- Trim the GPS HAT's through-hole leads short so they can't touch the XH housings.
- Keep the GPS HAT on top. Its patch antenna needs open sky, and this board's ground plane would block it from underneath.
- The Pi OS setup is the same as for the on-board GPS. The GPS HAT uses the same pins (TXD, RXD and GPIO4 for PPS), plus pins 27/28 for its ID EEPROM, which this board doesn't use.
- The assembly package's `with-Adafruit-GPS-HAT` folder has the BOM, pick-and-place file and drawing for this build.

**Connectors only.** Skip both the GPS and the RTC: leave off U3, U4, BT1, C2, C3, C5, R3, D1 and J12. What's left (the JST-XH connectors, J1, R1, R2, R4, R5, C1 and the J2 level shifter Q1, Q2, R6, R7) can all be soldered with an iron.

### Parts list by feature

| Feature | Qty | Ref | Part |
|---|---|---|---|
| Base | 1 | J1 | 2×20 female socket, 2.54 mm, 8.5 mm tall (Adafruit 2222), soldered on the **bottom** side. Use the stacking header (Adafruit 2223) instead if a HAT goes on top |
| Base | 1 | J9 | JST **S2B-XH-A(LF)(SN)** (5 V input) |
| Base | 0–1 | J10 | 18 AWG wire pair (optional heavy power input) |
| Base | 0–1 | C1 | Optional bulk capacitor: radial electrolytic, 220 µF 10 V, 6.3 mm diameter, 2.5 mm pitch (e.g. Rubycon 10YXS220MEFC6.3X11, 11 mm tall) |
| Base | 4 | — | M2.5 × 11 mm standoffs and screws |
| I2C LCD | 1 | J2 | JST **S4B-XH-A(LF)(SN)** |
| I2C LCD | 2 | Q1, Q2 | onsemi **BSS138** N-channel MOSFET, SOT-23 (level shifter) |
| I2C LCD | 2 | R6, R7 | 10 kΩ, 0805 (5 V-side pull-ups) |
| INA237 voltmeter | 1 | J3 | JST **S4B-XH-A(LF)(SN)** |
| Start button + LED | 1 | J4 | JST **S4B-XH-A(LF)(SN)** |
| Start button + LED | 1 | R1 | 330 Ω ¼ W axial (fit 0 Ω or a wire if the LED has its own resistor) |
| PWM fan | 1 | J5 | JST **S3B-XH-A(LF)(SN)** |
| PWM fan | 1 | R2 | **0 Ω**, 0805 (Noctua fan PWM; see v1.1 notes) |
| Trigger button | 1 | J6 | JST **S2B-XH-A(LF)(SN)** |
| Buzzer | 1 | J11 | JST **S2B-XH-A(LF)(SN)** |
| UART reader 1 | 1 | J8 | JST **S5B-XH-A(LF)(SN)** |
| UART reader 1 | 0–1 | R4 | 1 kΩ, 0805 (EN line) |
| UART reader 2 | 1 | J7 | JST **S5B-XH-A(LF)(SN)** |
| UART reader 2 | 0–1 | R5 | 1 kΩ, 0805 (EN line) |
| RTC | 1 | U4 | Maxim/ADI **DS3231SN#** RTC, SOIC-16 wide (300 mil) |
| RTC | 1 | C5 | 100 nF, 0805 |
| RTC and/or GPS | 1 | BT1 | **Keystone 3000** CR1220 holder (SMT) + one CR1220 cell |
| GPS | 1 | U3 | CDTop **PA1616D** GPS module (Adafruit #5186) |
| GPS | 1 | C2 | 10 µF, ≥ 6.3 V, X5R/X7R, 0805 |
| GPS | 1 | C3 | 100 nF, 0805 |
| GPS | 1 | R3 | 1 kΩ, 0805 (fix LED) |
| GPS | 1 | D1 | LED, 0805 (any colour; shows GPS fix status) |
| GPS | 0–1 | J12 | Hirose **U.FL-R-SMT-1** (only needed for an external antenna) |

The SMD resistors, capacitors and LED use hand-solder (larger) 0805 pads; Q1/Q2 are standard SOT-23. Manufacturer part numbers for every part are in the assembly package BOM.

## Having it assembled

Upload the gerbers zip and the BOM from the folder for your build (`full`, or `with-Adafruit-GPS-HAT`), and add that folder's centroid file and assembly drawing when the service asks for them. The notes file covers the board specs (ENIG preferred, 1.6 mm, 1 oz) and the things an assembler needs to know:
- J1 goes on the **bottom**; everything else is on the top, and all SMT is on the top. In the GPS-HAT build, J1 is the stacking header and C1 and the GPS parts are marked DNP.
- Don't install the coin cell or anything in J10.
- The PA1616D GPS module ships loose, not on tape. If the service can't buy it, buy it yourself (Adafruit #5186) and send it to them.
- The board has no fiducials. Most services add their own on the panel rails.

## Assembly order

1. **GPS module (U3) first**, if you're fitting it. Its pads are on the underside edges; they extend 0.5 mm past the module so you can see the joints. Use hot air or a hot plate with paste (the `.GTP` layer works for a stencil), or tin the board pads and reflow with hot air. A soldering iron alone won't reach under the module.
2. **DS3231 (U4)**, then the SOT-23 transistors (Q1/Q2), the 0805 parts, the u.FL connector and the coin-cell holder. These are all iron-solderable.
3. Then the through-hole parts: JST connectors, R1, C1, and J1 on the bottom (the plain socket, or the stacking header if a HAT goes on top).
4. Trim through-hole leads flush on the bottom. Insert the CR1220 with **+ facing up**: the holder's metal clip is +, and the round pad under the cell is −. The holder's open end faces the 40-pin header, so slide the cell in from that side (downward, toward J7) and pull it out the same way.

The fix LED blinks (1 s on, 1 s off) while the GPS is searching, and stays **off** once it has a fix. That's how the PA1616D's 3D-FIX output behaves.

## Raspberry Pi OS config

`/boot/firmware/config.txt`:
```
dtparam=i2c_arm=on
enable_uart=1
dtoverlay=disable-bt            # gives the full PL011 UART (ttyAMA0, pins 8/10) to the GPS
dtoverlay=pps-gpio,gpiopin=4    # GPS PPS -> /dev/pps0
dtoverlay=i2c-rtc,ds3231        # DS3231 -> /dev/rtc0 (hwclock)
dtoverlay=uart4                 # GPIO8/9  -> ttyAMA4 (J8)
dtoverlay=uart5                 # GPIO12/13 -> ttyAMA5 (J7)
dtoverlay=pwm-gpio-fan,fan_gpio=18  # PWM fan on GPIO18, speed set from the CPU temperature
```
By default `pwm-gpio-fan` runs the fan at 45% from 55 °C, 60% from 60 °C, 80% from 67.5 °C and 100% from 75 °C. Change the steps with `fan_temp0`–`fan_temp3` (millidegrees) and `fan_temp0_speed`–`fan_temp3_speed` (0–255) on the same line; `grep -A 40 pwm-gpio-fan /boot/firmware/overlays/README` lists every parameter.

Leave out the lines for features you haven't fitted; the **Build options** table shows which line goes with which feature. The notes below are for the GPS, whether it's the on-board one or an Adafruit GPS HAT:
- Remove `console=serial0,115200` from `/boot/firmware/cmdline.txt`, so the Linux console isn't on the GPS port.
- Run `sudo systemctl disable hciuart`.
- The GPS talks NMEA at 9600 baud on `/dev/ttyAMA0` (gpsd works with it).
- `disable-bt` turns off the Pi's Bluetooth. If you need Bluetooth, use `dtoverlay=miniuart-bt` instead, at the cost of a less stable Bluetooth link.

## Power and signal notes

- The HAT back-powers the Pi through GPIO pins 2 and 4. **Don't also plug in USB-C.** There is no back-feed, reverse-polarity or over-current protection.
- The 5 V copper is sized for the full ~20 W load. A JST-XH contact is rated 3 A (about 15 W). For more than that, feed power through J10 (18 AWG wires) instead of J9, or as well as J9.
- **Reader power:** the board was planned around readers of up to 7 W each. A TSL 3417 can draw up to 2.0 A (about 10 W at 5 V), and an M6e about 1.4–1.5 A at full RF power. The 5 V bus to J7/J8 (2.0 mm, with 1.5 mm branches) is wide enough for two 2 A readers, but J9's 3 A contact isn't: one TSL plus the Pi can pass 3 A. With a TSL fitted, feed power through J10. With two TSLs, use a supply of at least 30 W.
- The GPS draws about 30 mA, plus up to 30 mA for an external active antenna, and the RTC a fraction of a mA. With the INA237 on J3, the board's 3.3 V load is still well under 100 mA, all from the Pi's 3.3 V rail.
- **The Pi's GPIO is 3.3 V only.** Nothing may pull a Pi pin above 3.3 V.
  - **J2 (LCD)** is level-shifted, so it's safe for 5 V I2C devices: its SDA/SCL idle at 5 V through R6/R7 (and through the LCD backpack's own pull-ups, which can stay fitted). Q1/Q2 pass each low in both directions and keep the 5 V off the Pi. A PCF8574 LCD backpack at 5 V needs at least 3.5 V for a logic high, which it now gets. Keep the bus at the Pi's default 100 kHz, which is also the most the LCD's PCF8574 supports.
  - **J3 (INA237)** is on the Pi's 3.3 V bus directly. Power the INA237 from J3's 3.3 V, as wired, so its pull-ups go to 3.3 V. Don't plug a device with pull-ups to 5 V into J3; use J2 for that.
  - The UART readers get 5 V power, but their signal lines must be 3.3 V logic.
- GPIO8/9 (UART4) are shared with SPI0, so keep SPI0 disabled.
- J11 buzzer: use an active **piezo** buzzer that draws ≤ 10 mA at 3.3 V. Magnetic buzzers need a transistor.
- J5 fan: Noctua tach (green) unconnected, PWM (blue) to XH pin 3. The `pwm-gpio-fan` overlay drives it with software PWM on GPIO18 and sets the speed from the CPU temperature.

## Mechanical notes

- In the full build nothing stacks on top (see **Build options** for stacking an Adafruit GPS HAT). The tallest top-side parts are C1 if fitted (about 11 mm for the Rubycon part in the BOM), the GPS module (6.7 mm) and the XH connectors (6.1 mm). If your lid is low, use a shorter 220 µF can or leave C1 off.
- **Coin cell access:** the CR1220 slides in and out of BT1 from the header side. Keep the strip between BT1 and the header free of anything tall, and leave room for a fingernail or plastic tool. With an Adafruit GPS HAT stacked on top, you will probably need to lift it off to change the cell.
- **GPS sky view:** the built-in patch antenna sits on top of U3. It needs a non-metal lid and open sky above it. Indoors, or in a metal case, use an active antenna on J12; the module switches to it automatically.
- Trim leads flush on the bottom. The bottom is a solid ground plane under solder mask.
- The ground plane also runs around the mounting holes, so metal standoffs tie the HAT's ground to the Pi's (also grounded) mounting holes. That's intended.

## Ordering at OSH Park

Upload `PikaReader4Pi_HAT_v2.5_gerbers.zip` and check the layer previews. The board is about 5.69 sq in.
- **Medium run:** $1/sq in, 100 sq in minimum, quantities in multiples of 10, so **20 boards ≈ $114**.
- Prototype: $5/sq in per set of 3, about $28 per 3 boards.

## Design rules used

- Signal traces 0.30 mm; 3.3 V and VBAT 0.4 mm; 5 V power 0.8–2.0 mm.
- Clearance ≥ 0.20 mm everywhere (OSH Park minimum is 0.152 mm). The plane keeps 0.30 mm from other nets and uses 0.5 mm thermal reliefs on through-hole ground pins.
- Vias 0.8/0.4 mm, tented. The four vias inside the coin-cell − pad are deliberate.
- Copper (other than the ground plane) stays ≥ 0.4 mm from the board edge and ≥ 3.0 mm from mounting-hole centres.
- Finished drills: 0.4 (vias), 0.8 (R1/C1), 1.0 (header and XH), 1.3 (J10), 2.75 (NPTH mounting holes).
