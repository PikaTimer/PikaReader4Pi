# PikaReader4Pi HAT — v3.2

A 2-layer Raspberry Pi 4B HAT (65 × 56.5 mm, standard outline, four M2.5 holes) with JST connectors, and an optional GPS and real-time clock. It works anywhere in a HAT stack. The same bare board can be built three ways: see **Build options**.

**Status: design complete, not yet built.** It passes every rule check and an independent netlist check of the finished Gerbers. It hasn't been opened in KiCad or built. Before ordering 20, run KiCad's DRC and build a prototype set (see **First-board checks**).

For how the HAT fits into a complete unit, see the [GPIO Wiring](https://github.com/PikaTimer/PikaReader4Pi/wiki/GPIO-Wiring) wiki page.

## Design notes

| Area | Choice | Why |
|---|---|---|
| GPS (U3) | Quectel **LC76GABMD**, external antenna only | No patch antenna on the board, so it doesn't have to be on top of the stack |
| GPS antenna input | 12 dB resistor pad (R9, R10, R11), ESD part (D3), short-proof antenna supply (R8, L1) | Quectel allows less than 17 dB of total antenna gain; a 28 dB antenna would overload the module |
| RTC (U4) | Micro Crystal **RV-3032-C7** (temperature-compensated) | Low drift when powered off with no GPS, and very low battery drain |
| Coin cell (BT1) | Feeds the RTC only, and slides out to the **right edge** of the board | The GPS would drain it in months. It can be changed from the side with another board on top |
| 5 V input (J9) | **JST VH plug**, 2 pins, on the left edge | 10 A with 16 AWG wire, enough for the Pi and two readers, and the plug only fits one way round |
| 5 V protection | Q3 blocks a reversed supply, D4 clamps surges, D2 shows power | The plug is keyed, but a harness can still be made with its wires swapped |
| J4, J6 | Set back 6 mm from the right edge | They face the Pi's 16 mm tall USB jacks, and the plugs need the room |
| J5 (fan) | On the **bottom** edge, between J7 and J11 | Keeps it clear of the USB jacks too |
| Reader RX, buttons | 1 kΩ in series (R12–R15) | Protects the Pi from wiring mistakes and static |
| J1 | Stacking header (Adafruit 2223) by default | So a board can go on top |
| C1 | 5.8 mm tall SMD part | Fits under another board |
| FIX LED (D1) | **On = 3D fix.** Off = no fix | |
| 5 V copper | At least 2.6 mm wide from J9 to the Pi, 6.8 mm reader bus | Margin for two TSL 3417 readers |

**Software:** the on-board GPS talks at **115200 baud** (the Adafruit GPS HAT uses 9600), and takes Quectel `$PAIR` commands instead of `$PMTK`. GPIO7 (pin 26) resets it, for recovery only. Choose **Quectel LC76G** when `setup.sh` asks which GPS is fitted.

## Files

| File | Use |
|---|---|
| `PikaReader4Pi_HAT_v3.2_gerbers.zip` | **Upload this to oshpark.com.** Gerbers (Protel names) and drill file, ground plane filled, with a paste layer (`.GTP`) |
| `PikaReader4Pi_HAT_v3.2_assembly_package.zip` | For an assembly service, or to build it yourself: Gerbers, `BUILD_OPTIONS.txt`, and a folder for each of the three build options with its BOM, pick-and-place file, drawing, notes and solder paste stencil. It also has a copy of the designer's notes: where they differ from this file, follow this file |
| `PikaReader4Pi_HAT_v3.2_kicad_project.zip` | KiCad 7/8 project (`PikaReader4Pi_HAT.kicad_pcb` / `.kicad_sch` / `.kicad_pro`), everything above, and `generator/`. The ground plane is saved **unfilled**: press **B** after opening |
| `generator/` (in the KiCad zip) | Python scripts that produce everything. `verify_gerbers.py` checks the finished Gerbers against the schematic, and `verify_rf.py` checks the GPS antenna line |
| `preview_top.png`, `preview_bottom.png` | Renders of the Gerbers |

## Connector pinout (pin 1 = square pad)

"Pin n" is the Raspberry Pi's **physical** header pin.

| Ref | Function | Edge | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| J2 | I2C LCD (5 V logic) | left | SDA (pin 3 via Q1) | SCL (pin 5 via Q2) | **+5V** | GND | — |
| J3 | INA237 voltmeter | left | SDA (pin 3) | SCL (pin 5) | **+3.3V** | GND | — |
| J4 | Start button + Reading LED | right, set back | pin 40 (GPIO21) via R14 | GND | pin 36 (GPIO16) via R1 | GND | — |
| J6 | Trigger button | right, set back | pin 38 (GPIO20) via R15 | GND | — | — | — |
| J8 | UART reader 1 (ttyAMA4 on a Pi 4, ttyAMA3 on a Pi 5) | bottom | pin 21 (GPIO9, Pi RX) via R12 | pin 24 (GPIO8, Pi TX) | +5V | GND | EN: pin 29 (GPIO5) via R4 |
| J7 | UART reader 2 (ttyAMA5 on a Pi 4, ttyAMA4 on a Pi 5) | bottom | pin 33 (GPIO13, Pi RX) via R13 | pin 32 (GPIO12, Pi TX) | +5V | GND | EN: pin 31 (GPIO6) via R5 |
| J5 | 5 V PWM fan | bottom | +5V | GND | PWM: pin 12 (GPIO18) via R2 | — | — |
| J11 | Active piezo buzzer | bottom | pin 35 (GPIO19) | GND | — | — | — |
| J9 | 5 V input, **JST VH** | left | **+5V** (upper) | GND (lower) | — | — | — |
| J12 | u.FL, GPS antenna | — | | | | | |

Left edge, top to bottom: J2, J3, J9. Bottom edge, left to right: J8, J7, J5, J11. All of them are JST XH except J9 (JST VH) and J12.

J7 and J8 use the same pin order, so one harness fits either: the reader's **TX goes to pin 1** and its **RX to pin 2**. **Leave pin 5 (EN) empty unless the table in [Reader harness notes](#reader-harness-notes-j7--j8) says to use it:** some readers put 5 V on their enable pin, and a Pi pin takes 3.3 V.

On-board: GPS on pins 8/10 (UART0), PPS on pin 7 (GPIO4), GPS reset on pin 26 (GPIO7, active low). RTC at I2C address 0x51. 3.3 V comes from pin 17.

## Stacking

- **Any position works.** Use 11 mm standoffs between boards: the tallest part is J9's header, 8.5 mm. J1's pins still go about 5.9 mm into the next board's socket at that spacing.
- J9's plug is 10.5 mm tall, but that part sits outside the board edge, so it can be plugged in with a board on top.
- **Pins other boards must not use:** GPIO 2–9, 12–16 and 18–21. GPIO 2 and 3 (I2C) can be shared if addresses don't clash. GPIO 10, 11, 17 and 22–27 are free.
- **SPI HATs won't work**: J8 and the GPS reset use SPI0 pins.

## Power input (J9)

| Part | Number |
|---|---|
| Header on the board | JST **S2P-VH(LF)(SN)** (Digi-Key 455-S2P-VH-ND), 3.96 mm pitch, side entry. It is in the BOM |
| Plug housing | JST **VHR-2N** |
| Contacts (2) | JST **SVH-41T-P1.1**, 20 to 16 AWG, insulation 1.7 to 3.0 mm |

- **Wire it with 16 AWG for the full 10 A rating.** The upper pin is **+5 V**, the lower is GND. Check the polarity with a meter before the first plug-in.
- **Load:** a Pi 4B at full load with one TSL 3417 on J7 or J8 draws about 5 A, with two about 7 A. Two Chafon CF-E714 at their maximum (2.5 A each) make that about 8 A.
- **Voltage drop at 7 A (calculated):** about 30 mV in the board's 5 V copper to the Pi and 7 mV in the ground plane, up to 32 mV in Q3, and up to 0.14 V in new VH contacts at JST's limit. Use a **5.1 to 5.2 V** supply and short leads. Don't go higher: the CF-E714 and the ThingMagic M7e are specified for 5.25 V at most.
- **Space:** the plug reaches about 13 mm past the left edge, plus the wire bend. The header's bare pins reach about 8 mm. The plug sits above the Pi's microSD end, about 13 mm above the Pi's board, so keep the wires clear of the card.
- **The plug is keyed, but it doesn't stop a wrong voltage.** A 12 V supply on a VH plug fits, and would damage the board and the Pi. Label the harness.

## GPS antenna

Option 1 only: the other two have no J12.

Made for a **28 dB, 3–5 V active antenna with an SMA plug**, through a u.FL-to-SMA adapter on J12.

| Antenna gain (after cable loss) | R10 | R9, R11 |
|---|---|---|
| 17–28 dB (default) | 91 Ω | 82 Ω |
| Below 17 dB | 0 Ω | leave off |

- The pad brings 28 dB down to about 16 dB. The effect on sensitivity is small, about 0.1–0.4 dB of noise figure, because the antenna's own amplifier comes first.
- The antenna gets 3.3 V through R8 (22 Ω), about 3.1 V at 10 mA. A shorted cable draws about 150 mA, which R8 is rated for, so it must be a 0.5 W part.
- Keep the antenna away from the RFID reader antennas. Quectel recommends an antenna with a SAW filter ahead of its amplifier.
- Use a 50 Ω u.FL-to-SMA adapter and any 50 Ω extension cable. Don't use 75 Ω TV-type cable.

**Antenna line check (22 December 2026).** Quectel asks for 50 Ω, as short as possible. These figures are calculated from the finished Gerbers, not measured on a board:

| | Calculated |
|---|---|
| Impedance along the line | 47 to 53 Ω |
| VSWR seen by a 28 dB antenna | 1.2 |
| VSWR with the resistor pad bypassed (low-gain antenna) | 1.2 |
| Extra loss on top of the 12 dB pad | under 0.1 dB |

- **Length:** 15 mm from J12 to the module, including six small parts. At 50 Ω that loses about 0.1 dB, so it isn't too long.
- **Added capacitance:** D3 adds 0.06 pF (Quectel allows 0.6 pF). L1 is about 1.4 kΩ at the GPS frequency, so it barely loads the line.
- **If anything here moves,** keep the 0.20 mm gap to the ground copper and run `generator/verify_rf.py`. The 50 Ω figure is for OSH Park's 2-layer board (1.52 mm core); a thinner board would need new widths.

## Reader harness notes (J7 / J8)

**Experimental.** None of this wiring has been tried with a real module yet. It comes from the makers' documents. PikaReader's drivers for these modules are experimental too: see [UART (Serial) Reader Modules](https://github.com/PikaTimer/PikaReader/blob/master/Gory%20Details.md#uart-serial-reader-modules) in its Gory Details.

Use 5-pin XHP-5 housings on these two connectors. **Most harnesses leave cavity 5 (EN) empty.** Pin 5 is a plain 3.3 V GPIO output through a 1 kΩ resistor. PikaReader and PikaReader4Pi never change it: only a `gpio=` line in `config.txt` does.

| Reader | Its enable pin | EN (XH pin 5) | Do this |
|---|---|---|---|
| ThingMagic **M7e** Hecto, Mega and Tera (carrier boards) | RUN (pin 14): high or open = run. **Pulled up to its 5 V supply inside the module** | **Leave empty** | Leave the module's pin 14 open. Some documents call it "RUN/SHUTDOWN", but it isn't the M6e's SHUTDOWN: tying it to GND turns the module **off**. |
| ThingMagic **M7e** Pico and Deka | Not checked: their guides haven't been read | **Leave empty** | Treat them like the other M7e modules, and check the pinout and the enable pin in the guide first. |
| Chafon **CF-E714** | EN (pin 14): high or open = run. **Pulled up to 5 V inside the module** (10 kΩ) | **Leave empty** | Leave the module's pin 14 open. |
| ThingMagic **M6e** (full size) | SHUTDOWN (pin 14): **low** = run | **Leave empty** | Tie the module's pin 14 to GND in the harness. Leave RESET (pin 15) open. |
| ThingMagic **M6e Nano** | ENABLE: high or open = run | **Leave empty** | Leave ENABLE open. |
| Chafon **MU914** | EN (pin 14): **high** = run, 3.3 V level | Wire it to pin 14 | Add the `gpio=` line below. **Never tie EN to +5 V**: Chafon gives its logic high as 2–3.3 V. NRST (pin 15) is an active-low reset. Chafon's page doesn't say whether it has a pull-up, so check before leaving it open. |
| **TSL** 311x and 341x | ENABLE (pin 5): over 2 V = run. **Open or GND = off** | Empty, or wired to module pin 5 | **Always on (simplest):** tie module pin 5 to its +VDCIN pins (1–4) in the harness, and leave XH pin 5 empty. **Or** wire module pin 5 to XH pin 5 and add the `gpio=` line below. **Never both:** that feeds 5 V into the Pi pin. Full wiring is below. |

**Before you plug a new harness into the board:** power the module through it from a separate 5 V supply, and measure every cavity that goes to the Pi. Pin 1 (the reader's TX, while idle) and pin 5, if it is wired, must read **3.3 V or less**.

**Label every harness with its module.** The 15-pin ones look the same but aren't interchangeable: an M6e harness keeps an M7e or a CF-E714 switched off, and their harness leaves an M6e off.

**Turning EN on at boot.** Only if XH pin 5 is wired, add the line for that connector to `config.txt`. `setup.sh` does it when you tell it that EN is wired:
```
# J8: EN high from boot
gpio=5=op,dh
# J7: EN high from boot
gpio=6=op,dh
```
Without it, GPIO5 and GPIO6 are inputs with the Pi's weak pull-up (GPIO0–8 default high; GPIO9–27 default low), which isn't guaranteed to turn a reader on. To switch a reader off and on by hand: `pinctrl set 5 op dl`, then `pinctrl set 5 op dh`.

### 15-pin harness (M7e carrier boards, M6e, CF-E714, MU914)

These share one 1.25 mm, 15-pin layout, so one harness suits them all except for pin 14:

| Module pin | Signal | Connect to |
|---|---|---|
| 1, 2 | GND | XH pin 4 (GND), both |
| 3, 4 | +5 V | XH pin 3 (+5 V), both |
| 9 | Module RX | XH pin 2 (Pi TX) |
| 10 | Module TX | XH pin 1 (Pi RX) |
| 14 | Enable | See the table above |
| 5–8, 11–13 | GPIO, or not connected | Leave unconnected |
| 15 | Reset, or not connected | Leave unconnected |

- **Connector on the M7e carrier boards:** Molex 53261-1571. It mates with housing **51021-1500** and crimps **63811-0300**, rated 1 A per contact. That is why both power pins and both ground pins must be connected.
- **CF-E714:** 1.5 A typical, 2.5 A maximum. Its datasheet doesn't name the connector. If it is the same Molex family, 2.5 A is more than its two power contacts are rated for, so check with Chafon before running it at full power.
- **M7e power:** about 3.1 W (Hecto), 5.75 W (Mega) and 7.2 W (Tera). A Tera can take up to 11 W with a badly matched antenna.
- **M6e power:** about 1.4–1.5 A at full RF power.
- **MU914:** takes up to 5.5 V, and talks at 115200 baud.
- The M6e Nano has no such connector: it is soldered to a carrier or breakout board. See **UART logic levels** below before you use one.

### TSL 3417 harness wiring

The 311x modules have the same pinout. The module has an 18-pin, 0.5 mm FPC connector (Molex 503480-1800; TSL lists Molex 0151660183 or 0152660183 flex cables), so the harness needs an FPC breakout between the flex cable and the JST-XH plug.

| TSL module pin | Signal | Connect to |
|---|---|---|
| 1–4 | +VDCIN (5–15 V) | XH pin 3 (+5 V) |
| 5 | ENABLE | Module pins 1–4 (always on), **or** XH pin 5 with the `gpio=` line. Never both |
| 8 | USART1_TX (from module) | XH pin 1 (Pi RX) |
| 9 | USART1_RX (to module) | XH pin 2 (Pi TX) |
| 14 | Internal use only | **GND**. TSL says this pin must be grounded |
| 15–18 | GND | XH pin 4 (GND) |
| 6, 7, 10, 11 | I2C, USB | Leave unconnected |
| 12, 13 | Inventory stop / start | Leave unconnected if the module's bootloader is v1.18 or later (they have internal pull-ups). Older bootloaders need 10 kΩ pull-ups to 3.3 V, which this connector can't supply |

- The UART is 3.3 V TTL (5 V tolerant), 921600 baud 8N1 by default.
- The module draws up to 2.0 A from +VDCIN (the figure varies with supply voltage), so allow about 10 W per reader at 5 V. See **Power notes**.
- The guide's absolute-maximum table numbers ENABLE as pin 4 and VDCIN as pins 1–3. Its pin table, colour coding and text all say VDCIN is 1–4 and ENABLE is 5, so pin 5 is almost certainly right, but confirm with TSL before building a batch of harnesses.

**UART logic levels.** The readers above have 3.3 V UARTs at the module pins, so J7/J8 connect to them directly; the Pi's RX pins must never see more than 3.3 V. Breakout boards can change that: SparkFun's M6e-Nano "Simultaneous RFID Reader" board shifts the UART up to its 5 V supply (TXB0104), so its TX would drive 5 V into the Pi. Use the bare module, or rework that board, for J7/J8. Before connecting any new reader or breakout, power it and measure its TX pin while idle: it must read 3.3 V or less.

The board also puts 1 kΩ in series with both reader RX lines (R12, R13), so a reader that drives 5 V by mistake pushes only about 1 mA into the Pi. The 1 kΩ resistors protect the GPIOs from a mis-wired harness. They aren't level shifters: if a reader's enable pin is pulled up to 5 V internally, about 1 mA flows into the Pi pin's protection diode. That won't damage it quickly, but don't rely on it: leave EN empty for those readers (see the table above).

## Build options

The bare board is the same for all three. The assembly package has a folder for each:

| Option | Folder | External | Unique parts | Components (SMT + through-hole) |
|---|---|---|---|---|
| **1. Full build:** connectors, GPS and RTC | `full` | — | 29 | 49 (39 + 10) |
| **2. Connectors and RTC** | `with-Adafruit-GPS-HAT` | GPS | 18 | 33 (23 + 10) |
| **3. Connectors only** | `connectors-only` | GPS and RTC | 15 | 27 (17 + 10) |

Option 3 still has the 5 V protection, the power LED and the small parts the connectors need. Which parts belong to which feature:

| Feature | Parts | Pi OS setup |
|---|---|---|
| **Base** (always) | J1, J9, Q3, D4, C1, D2, R16 | — |
| I2C LCD | J2, Q1, Q2, R6, R7 | `dtparam=i2c_arm=on` |
| INA237 voltmeter | J3 | `dtparam=i2c_arm=on` |
| Start button + Reading LED | J4, R1, R14 | `gpio=21=ip,pu` |
| Trigger button | J6, R15 | `gpio=20=ip,pu` |
| PWM fan | J5, R2 | `dtoverlay=pwm-fan` |
| Buzzer | J11 | — |
| UART reader 1 | J8, R12; R4 if EN is used | `dtoverlay=uart4` (Pi 5: `uart3-pi5`) |
| UART reader 2 | J7, R13; R5 if EN is used | `dtoverlay=uart5` (Pi 5: `uart4-pi5`) |
| Real-time clock | U4, C5, C10, R17, R18, BT1 + CR1225 | `dtoverlay=i2c-rtc,rv3032`, plus the one-time setup below |
| GPS | U3, C2, C3, C6–C9, L1, R3, R8–R11, D1, D3, J12 | `disable-bt`, `pps-gpio`, serial console off |

R12–R15 are in series with their signals: a feature doesn't work without its resistor. **Q3 is needed in every build.** Without it no 5 V reaches the board.

**With an Adafruit Ultimate GPS HAT (#2324):** leave off all the GPS parts above and stack that HAT on top, because its patch antenna needs open sky. Never fit both: they would drive the same Pi pins. Options 2 and 3 are built this way. The Adafruit HAT stays at 9600 baud.

**With an external RTC (option 3):** plug an Adafruit PiRTC (DS3231, #4282) onto the header pins of the top board, or connect another 3.3 V I2C clock board to header pins 3 and 5, or share J3. In `config.txt`, replace `rv3032` with that chip's name, for example `dtoverlay=i2c-rtc,ds3231`. Skip **RTC setup** below, which is only for the on-board RV-3032. Never fit both clocks: the Pi would have two.

The full parts list, with part numbers, is in the assembly package BOM.

## Parts cost

| | Per board | 20 boards |
|---|---|---|
| Option 1, full build | $19.83 | $397 |
| Option 2, connectors and RTC | $10.63 | $213 |
| Option 3, connectors only | $7.89 | $158 |

Prices are for a 20-board build, checked 2 to 27 December 2026; small resistors and capacitors are estimates. This excludes the PCB, stencil, coin cell, standoffs, J9's plug, antenna and u.FL adapter, and the external GPS and RTC that options 2 and 3 need.

Stock to watch: Digi-Key showed 306 LC76GABMD. If the SI4497DY is short, the SI4459ADY has the same pinout. For the RTC, **don't substitute the RV-3028-C7**: same size, but not temperature-compensated.

## Raspberry Pi OS config

**`setup.sh` does all of this except the optional button pull-ups.** It turns on a reader UART when you tell it that a reader is on J8 or J7. Answer its GPS and real-time clock questions to match the build option:

| Option | Which GPS is it? | Real-time clock |
|---|---|---|
| 1 | **Quectel LC76G** | **rv3032** |
| 2 | **Adafruit / PA1616D** | **rv3032**. With this GPS it suggests `ds3231`, so change it |
| 3 | **Adafruit / PA1616D** | **ds3231** for a DS3231 board such as the PiRTC |

The rest of this section, and the next three, are for setting a unit up by hand or checking it. See also [Prepping the Raspberry Pi](https://github.com/PikaTimer/PikaReader4Pi/wiki/Prepping-the-Raspberry-PI).

`/boot/firmware/config.txt`:
```
dtparam=i2c_arm=on
enable_uart=1
# Full UART (ttyAMA0, pins 8/10) for the GPS
dtoverlay=disable-bt
# GPS PPS -> /dev/pps0
dtoverlay=pps-gpio,gpiopin=4
# RV-3032 -> /dev/rtc0 (option 3: use the external RTC's chip name, e.g. ds3231)
dtoverlay=i2c-rtc,rv3032
# Reader on J8: GPIO8/9 -> ttyAMA4 (Pi 5: dtoverlay=uart3-pi5 -> ttyAMA3)
dtoverlay=uart4
# Reader on J7: GPIO12/13 -> ttyAMA5 (Pi 5: dtoverlay=uart4-pi5 -> ttyAMA4)
dtoverlay=uart5
# PWM fan on GPIO18, speed set from the CPU temperature (kernel 6.18.50 or later)
dtoverlay=pwm-fan
# Optional: button pull-ups from power-on (PikaReader4Pi turns them on when it starts)
gpio=20,21=ip,pu
```
- Remove `console=serial0,115200` from `/boot/firmware/cmdline.txt`, and run `sudo systemctl disable hciuart`.
- The on-board GPS sends NMEA at **115200 baud** on `/dev/serial0` (`/dev/ttyAMA0`). gpsd detects this by itself. Change any code that opens the port at 9600.
- To reset the on-board GPS (recovery only, not needed at boot), pull GPIO7 low for at least 100 ms, then release it: `pinctrl set 7 op dl; sleep 0.2; pinctrl set 7 ip pn`. The module has its own pull-up to 1.8 V. The pin accepts up to 3.6 V, so the Pi's weak pull-up at power-on is safe.
- `disable-bt` turns off Bluetooth.
- **Reader device names:** `/dev/ttyAMA4` is J8 on a Pi 4 but J7 on a Pi 5. The Pi 5 names come from the kernel's device tree and haven't been tried on a board.
- **Keep SPI off** (it is off by default): `sudo raspi-config nonint do_spi 1`. J8 and the GPS reset use SPI0's pins.
- `pwm-fan` drives GPIO18 at 25 kHz with the Pi's PWM hardware, which is what Noctua specifies for its PWM fans. It needs kernel 6.18.50 or later. Use it instead of `pwm-gpio-fan`, which pulses at only 50 Hz (the designer's notes in the zips still name that one). On a Pi 5 it needs a small change: see [PWM fan on pin 12](https://github.com/PikaTimer/PikaReader4Pi/wiki/Prepping-the-Raspberry-PI#pwm-fan-on-pin-12).
- The kernel sets the fan speed, so don't also run a fan script on GPIO18. By default the fan starts at 50 °C (29 %) and steps up at 60, 67.5 and 75 °C (98 %). To change that, add for example `,fan_temp0=55000`.

## RTC setup, once per board

Options 1 and 2 only.

**The RV-3032 ships with battery switchover turned off.** Until it is turned on, the clock loses its time at the first power-off. The setting is stored in the chip.

`setup.sh` turns it on if you choose **rv3032**. It also sets the RTC's time if the Pi's clock is synced by then; if not, chrony sets it within about 11 minutes of syncing. To do it by hand, with the coin cell in and the Pi's clock correct:
```
# Battery switchover on (level mode)
sudo hwclock --param-set bsm=2
# Must report 0x2
sudo hwclock --param-get bsm
# Set the time
sudo hwclock --systohc --utc
```
**Test every board:** pull the power for 10 minutes, boot with no network and no antenna, and compare `date` with a phone.

- `hwclock` needs `util-linux-extra` 2.38 or later (Raspberry Pi OS Bookworm or newer). A read error before the time is first set is normal.
- **Don't use `backup-switchover-mode=3` in config.txt.** The Pi overlay README calls mode 3 level switching, but in the RV-3032 manual 3 means disabled.
- **Never set the trickle-charge options.** The CR1225 isn't rechargeable.
- None of this has been tried on a board yet.

## PPS and time sync

This section is written for the on-board GPS (option 1). With an Adafruit GPS HAT (options 2 and 3), start from `offset 0.200` and measure it the same way.

- **PPS accuracy is 30 ns RMS**. The Pi's own timing of the pulse varies by a few microseconds, so the difference doesn't show.
- **Measure the NMEA offset for this GPS** (see **chrony settings**). A value tuned for a GPS at 9600 baud doesn't apply, because messages arrive sooner at 115200.
- **No fix, no PPS.** By default the LC76G sends PPS only while it has a 3D fix (from a preliminary Quectel protocol document; check on the first board). The Pi's clock then runs on its own until the fix returns. `$PAIR752,1,100` keeps the pulse going after a lost fix, but it drifts, so the default is safer.

### chrony settings

Not yet run on a board. The pulse marks the start of a second; the NMEA message says which second it is. chrony's `lock` pairs them, so the clock lands on the wrong second if the NMEA `offset` is far enough out.

`/etc/chrony/conf.d/pikareader.conf` (written by `setup.sh`):
```
# 0.100 is a starting value: measure it
refclock SHM 0 refid NMEA offset 0.100 precision 1e-3 poll 3 noselect
# Comment out the next line while measuring
refclock PPS /dev/pps0 refid PPS lock NMEA poll 3
# With no GPS or network, serve the RTC-backed clock
local stratum 8
```
Keep the default `pool`, `makestep` and `rtcsync` lines in `/etc/chrony/chrony.conf`, and remove any other `refclock` lines. PikaReader4Pi needs `local stratum 8`: without it, a unit with no GPS and no network waits on the time-sync screen.

`/etc/default/gpsd`:
```
START_DAEMON="true"
USBAUTO="false"
DEVICES="/dev/serial0 /dev/pps0"
GPSD_OPTIONS="-n"
```
Then `sudo systemctl enable gpsd.service`, so gpsd starts at boot and not only when a program connects to it.

**Measuring the offset** (once per hardware and firmware version, with internet and a 3D fix). `setup.sh` leaves these steps on the unit in `/opt/pikareader/doc/gps-offset.txt`:
1. Set `offset 0.0`, comment out the PPS line, and restart chrony and gpsd.
2. After 30 minutes or more, run `chronyc sourcestats` and read the Offset column for NMEA.
3. Use that number, in seconds and with the same sign, as `offset`. +140ms becomes `offset 0.140`.
4. Restore the PPS line and restart both.
5. Run `chronyc sources`. PPS should show `*`, and the internet servers should agree within tens of milliseconds. About 1000 ms apart means the wrong second.

Measure again after changing the baud rate, update rate, NMEA messages or GPS firmware.

| NMEA offset error | Result (chrony 4.1 or later) |
|---|---|
| Under 0.4 s | Right second |
| 0.4 to 0.6 s | Pulse ignored |
| 0.6 to 1.4 s | **Wrong second** |

Before chrony 4.1 the limit is 0.2 s, so 0.8 to 1.2 s gives the wrong second.

- **Never use `offset 0.9999`.** It is a placeholder in the gpsd guide that many examples copy. It shifts the time by a whole second.
- **Don't add `trust` to the PPS line.** Without it, internet servers can outvote a PPS that is on the wrong second.
- **Units that only ever have GPS and the RTC:** nothing in the field will outvote a wrong second, so measure the offset on the bench, with internet, before the unit ships. The RTC can't be relied on to catch it, because it can be more than a second out itself after 5 days off.
- **Each time out,** let the unit run with a fix for at least 15 minutes at some point. `rtcsync` copies the time to the RTC every 11 minutes, so pulling the power loses nothing after that.
- **Before a race**, have the software run `chronyc waitsync 30 0.01`. It waits up to 5 minutes for the clock to be within 10 ms, so the clock doesn't step after the start. If it times out (indoors, no internet), the unit is on RTC time.
- **Cold start:** a GPS can report UTC a few seconds wrong until it has the current leap-second count, which satellites send every 12.5 minutes. This GPS always starts cold, so compare it with internet time in the first minutes after power-on, on the first board.

## Clock behaviour without GPS

At start-up the Pi takes its time from the RTC, then corrects it when the GPS gets a fix. The GPS always starts cold, so expect about half a minute to a first fix in open sky.

| Time off | Drift at ±1.5 ppm (0 to 50 °C) | With first-year ageing at its limit (±3 ppm more) |
|---|---|---|
| 5 days | up to 0.65 s | up to 1.9 s |
| 7 days | up to 0.9 s | up to 2.7 s |

These figures are for the on-board RTC (options 1 and 2) alone. Without the `hwclock` step below, add up to 0.5 s.

The Linux driver can store a trim value in the chip, so a unit that drifts steadily could be corrected against GPS.

**How these units are used:** off for about 5 days at a time, and switched off by pulling the power. There is no clean shutdown. That means:
- **Remove `fake-hwclock`** (`sudo apt remove fake-hwclock`). It saves the time hourly and at shutdown, and can put that old time back at boot, over the RTC's. Raspberry Pi OS Trixie images no longer include it; Bookworm and upgraded systems may.
- **Read the RTC precisely at boot.** The kernel reads whole seconds and adds half a second as a guess, so it can be 0.5 s out. `hwclock` waits for the second to change. `setup.sh` installs `/etc/udev/rules.d/85-pikareader-rtc.rules`, which runs it as soon as the RTC's driver loads:
  ```
  ACTION=="add", SUBSYSTEM=="rtc", KERNEL=="rtc0", RUN+="/usr/sbin/hwclock --rtc=/dev/%k --hctosys"
  ```
  If `hwclock` is missing, install `util-linux-extra`.
- **Don't reset the GPS at boot.** It starts by itself when power is applied and searches for satellites while the Pi boots, so a reset would throw that head start away. Keep GPIO7 for recovery: if the GPS sends no messages at all (no fix is normal indoors), reset it, or unplug the unit for a few seconds. The likely cause would be a very quick unplug and replug: Quectel wants the supply below 0.1 V for at least 1 s before a restart.
- **Files:** losing the last 5 to 10 seconds of data is acceptable, because the user has finished collecting by the time power is pulled. Full journaling meets that: with `data=journal`, everything is written about every 5 s. Check it with `grep data= /proc/fs/ext4/*/options`. If it says `data=ordered` (the default), up to about 35 s can be lost. Either turn on `data=journal` (`setup.sh` offers this, with `commit=1`), or put `vm.dirty_expire_centisecs=500` in `/etc/sysctl.d/90-writeback.conf`, which brings it to about 10 s.
- **No power hold-up** (decided 22 December 2026, to keep the unit simple).

### Coin cell

Options 1 and 2 only: option 3 has no coin-cell holder.

**Fit a CR1225** (48 mAh; a CR1220 also fits). The RTC draws 0.17 µA typical and 0.27 µA at most, so the cell's own ageing sets the limit: about 10 years. A yearly change is no longer needed; every 5 years is plenty. The cell isn't used while the board has power.

The GPS isn't on the cell, on purpose. It would cut the life to months, and after about 3 days off it saves only about 3 seconds per start. A CR2032 for both was looked at and dropped: the gain is small, and it needs a bigger holder and extra parts.

## Power notes

- The board powers the Pi through header pins 2 and 4. **Don't also plug in USB-C.** Q3 blocks a reversed supply, but not current flowing back out of the board.
- **There is no fuse on the board.** Fuse the supply lead at 10 A or less.
- For J9's plug, wire size and voltage drop, see **Power input (J9)**.
- A TSL 3417 can draw 2.0 A and a Pi 4B up to 3 A. For two TSLs use a 5 V supply of at least 35 W, and for two CF-E714 (2.5 A each) at least 40 W.
- **The M7e needs a clean supply:** 5 V ±5 %, with less than 25 mV of ripple (less than 11 mV below 100 kHz). ThingMagic gives these as the minimum to avoid damaging the module. Check the 5 V converter's datasheet, or measure it under load.
- **Reader modules get hot.** Mount the CF-E714 with its heat sink face firmly against a metal plate, and give the others the cooling their guides ask for.
- **Never transmit into an open antenna port.** ThingMagic warns that it can damage the module. Disable the ports you don't use in PikaReader's config, and start testing at `Low` power.
- D4 protects against short surges, not a wrong supply.
- **Pi GPIO is 3.3 V only.** J2 is level-shifted for 5 V devices; J3 is on the 3.3 V bus. Reader signal lines must be 3.3 V.
- GPIO8/9 (J8) and GPIO7 (GPS reset) are SPI0 pins, so keep SPI0 disabled.
- J11: use an active **piezo** buzzer drawing 10 mA or less at 3.3 V. It runs straight from GPIO19; a 5 V driver was considered and dropped. For more volume, try PUI Audio AI-4228-TF-LW140-3-R (about $3.70, 41.8 mm panel mount, 3–20 V, 105 dB at 10 cm on 12 V). Estimated about 94 dB on 3.3 V, against about 75 dB for small ones; not yet tested. Mount it with the sound hole facing out of the case.
- J5: leave the fan's tach wire unconnected.

## Assembly

Made for **stencil and hot plate**. All SMT parts are on top and the bottom is flat, so the bare board sits flat on the plate as long as no through-hole part is fitted first. Option 3 has no parts with pads underneath, so it can also be soldered with an iron.

**Stencil:** use the one for your build, from its folder in the assembly package. Option 2's stencil leaves the pads of the 16 GPS parts closed; option 3's also closes the 6 RTC parts, including the coin-cell holder. The `.GTP` in the Gerber zip is for the full build only. Openings are 1:1 with the pads; 0.12 mm (5 mil) steel suggested. Quectel's separate stencil guide for the GPS module wasn't available to check against.

1. **Print paste and place all the SMT parts.** Watch these (U3 and D1 are only in option 1, U4 only in options 1 and 2):

| Part | Pin 1 |
|---|---|
| U3 (GPS) | dot at the **upper right** |
| U4 (RTC, 3.2 × 1.5 mm) | dot at the **lower right** |
| Q3 | dot at the **lower right** |
| D1, D2, D4 | silkscreen bar = cathode |
| C1 | silkscreen + |

2. **Reflow once.** Quectel allows the GPS module (option 1) only one reflow, so finish all the SMT in one pass. Limits for lead-free paste, measured on the board and not on the plate: 150–200 °C for 70–120 s, above 217 °C for 40–70 s, peak 235–246 °C, never above 246 °C. (The peak is from Quectel's LC76G guide, the times from its guides for similar modules.) Try the plate on a spare board with a thermocouple first.
3. **Inspect U3 and U4**, if your option has them. U4's pads are mostly under the part, so check it with a magnifier for bridges. Hot-air rework on U4: 270 °C or less.
4. **Then solder the through-hole parts by hand:** the JST connectors, with J9 on the left edge, and J1 on the **bottom**. J9's two pins are thicker than the rest and its GND pin joins the ground plane, so they need more heat. Don't trim J1's pins.
5. **Don't clean the board ultrasonically** (options 1 and 2). It can break the crystal inside U4.
6. Options 1 and 2: keep solder and flux off the round pad under BT1: it is the cell's negative contact. Insert the CR1225 from the right, **+ facing up**.
7. Options 1 and 2: do the **RTC setup**.

**The GPS module (option 1) is moisture-sensitive (MSL 3).** Solder it within 168 hours of opening its bag, or within 24 hours if the room is humid (over 60 %) or you don't know how it was stored. Past that, take it out of the tape, bake it for 8 hours at 120 °C, and solder it within 24 hours of baking.

## First-board checks

1. Open the project in KiCad, press B, and run DRC and ERC.
2. Before connecting a Pi, feed 5 V from a current-limited supply: the PWR LED lights. Then reverse the supply (use a test lead, not a finished harness): nothing should light and no current should flow.
3. Fit it on a Pi 4B and plug everything in. J4 and J6 should clear the USB jacks by about 3.5 mm. The plugs along the bottom edge are 0.4 mm apart, so check they go in side by side.
4. Check J9's fit: pins in the holes, plug latching, and room in the enclosure.
5. Run `i2cdetect -y 1`: the on-board RTC shows at 51, and a DS3231 at 68 (or UU once the driver has it).
6. Check each reader harness as described in **Reader harness notes** before it goes near a Pi. With both readers running from J7 and J8, measure the voltage at header pins 2 and 6. It should stay above 4.8 V. Feel J9 and Q3 after 10 minutes: warm is fine, too hot to touch isn't.
7. Do the RTC setup (options 1 and 2) and the 10-minute power-off test. Then leave it off for 5 days and check the drift.
8. With the antenna in open sky, check for a fix. **Then repeat with both RFID readers transmitting at full power.** This is the main thing the design can't prove on paper.
9. With a PWM fan on J5, check that it changes speed and runs quietly. The test commands are in [PWM fan on pin 12](https://github.com/PikaTimer/PikaReader4Pi/wiki/Prepping-the-Raspberry-PI#pwm-fan-on-pin-12).

## Ordering at OSH Park

Upload `PikaReader4Pi_HAT_v3.2_gerbers.zip`. The board is about 5.69 sq in: a prototype set of 3 is about $28, and 20 boards on the medium run about $114.

## Design rules used

- Signals 0.30 mm; 3.3 V and VBAT 0.4 mm. Clearance at least 0.20 mm (OSH Park minimum 0.152 mm). Vias 0.8/0.4 mm, tented.
- Bottom layer is a solid ground plane with 0.30 mm clearance.
- Antenna line: 50 Ω coplanar, 0.95 mm wide (0.8 mm at the module) with ground 0.20 to 0.23 mm away on both sides, 15 mm long including its parts. Other nets keep 0.8 mm or more away on both layers, and the fan and reader tracks stay out of the whole antenna area.
- Quectel suggests 3 mm between the GPS module and other parts. The closest here are C2, C3 and C9, about 2.1 mm away, because they filter its supply.
- 5 V copper: 2.9 mm from J9 to Q3, 3.4 mm on to the reader bus, 6.8 mm for the bus itself, 2.6 to 2.8 mm up to the Pi.
- Finished drills: 0.4, 1.0, 1.7 (J9) and 2.75 mm (mounting holes, unplated).
