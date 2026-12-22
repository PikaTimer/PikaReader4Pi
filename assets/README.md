# PikaReader4Pi HAT — v3.0

A 2-layer Raspberry Pi 4B HAT (65 × 56.5 mm, standard outline, four M2.5 holes) with JST-XH connectors, GPS and a real-time clock. It works anywhere in a HAT stack.

**Status: design complete, not yet built.** It passes every rule check and an independent netlist check of the finished Gerbers. It hasn't been opened in KiCad or built. Before ordering 20, run KiCad's DRC and build a prototype set (see **First-board checks**).

For how the HAT fits into a complete unit, see the [GPIO Wiring](https://github.com/PikaTimer/PikaReader4Pi/wiki/GPIO-Wiring) wiki page.

## Design notes

| Area | Choice | Why |
|---|---|---|
| GPS (U3) | Quectel **LC76GABMD**, external antenna only | No patch antenna on the board, so it doesn't have to be on top of the stack |
| GPS antenna input | 12 dB resistor pad (R9, R10, R11), ESD part (D3), short-proof antenna supply (R8, L1) | Quectel allows less than 17 dB of total antenna gain; a 28 dB antenna would overload the module |
| RTC (U4) | DS3231SN (TCXO) | Low drift when powered off with no GPS |
| Coin cell (BT1) | Feeds the RTC only, and slides out to the **right edge** of the board | Should last about 5 years (see **Clock behaviour without GPS**), and can be changed from the side with another board on top |
| 5 V input (J9) | **2.54 mm screw terminal** (Adafruit 2138), wires enter at the bottom edge | No crimping for the supply wires |
| 5 V protection | Q3 blocks a reversed supply, D4 clamps surges, D2 shows power | Bare wires in a screw terminal are easy to swap |
| J4, J6 | Set back 6 mm from the right edge | They face the Pi's 16 mm tall USB jacks, and the plugs need the room |
| J5 (fan) | On the **left** edge, below J3 | Same reason |
| Reader RX, buttons | 1 kΩ in series (R12–R15) | Protects the Pi from wiring mistakes and static |
| J1 | Stacking header (Adafruit 2223) by default | So a board can go on top |
| C1 | 5.8 mm tall SMD part | Fits under another board |
| FIX LED (D1) | **On = 3D fix.** Off = no fix | |
| 5 V copper | 2.8 mm trunk to the Pi, 6.8 mm reader bus | Margin for two TSL 3417 readers |

**Software:** the on-board GPS talks at **115200 baud** (the Adafruit GPS HAT uses 9600), and takes Quectel `$PAIR` commands instead of `$PMTK`. GPIO7 (pin 26) resets it, for recovery only. Choose **Quectel LC76G** when `setup.sh` asks which GPS is fitted.

## Files

| File | Use |
|---|---|
| `PikaReader4Pi_HAT_v3.0_gerbers.zip` | **Upload this to oshpark.com.** Gerbers (Protel names) and drill file, ground plane filled, with a paste layer (`.GTP`) |
| `PikaReader4Pi_HAT_v3.0_kicad_project.zip` | KiCad 7/8 project (`PikaReader4Pi_HAT.kicad_pcb` / `.kicad_sch` / `.kicad_pro`), plus `generator/`. The ground plane is saved **unfilled**: press **B** after opening |
| `PikaReader4Pi_HAT_v3.0_assembly_package.zip` | For an assembly service: Gerbers, plus BOM, pick-and-place file, drawing, notes and stencil for two builds, `full` and `with-Adafruit-GPS-HAT` |
| `PikaReader4Pi_HAT_v3.0_full_stencil.zip`, `PikaReader4Pi_HAT_v3.0_with-Adafruit-GPS-HAT_stencil.zip` | Solder paste stencils, one per build: top paste and board outline. Also inside the assembly package |
| `generator/` (in the KiCad zip) | Python scripts that produce everything. `verify_gerbers.py` checks the finished Gerbers against the schematic |
| `preview_top.png`, `preview_bottom.png`, `preview_stencils.png` | Renders of the Gerbers and the two stencils |

## Connector pinout (pin 1 = square pad)

"Pin n" is the Raspberry Pi's **physical** header pin.

| Ref | Function | Edge | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| J2 | I2C LCD (5 V logic) | left | SDA (pin 3 via Q1) | SCL (pin 5 via Q2) | **+5V** | GND | — |
| J3 | INA237 voltmeter | left | SDA (pin 3) | SCL (pin 5) | **+3.3V** | GND | — |
| J5 | 5 V PWM fan | left | +5V | GND | PWM: pin 12 (GPIO18) via R2 | — | — |
| J4 | Start button + Reading LED | right, set back | pin 40 (GPIO21) via R14 | GND | pin 36 (GPIO16) via R1 | GND | — |
| J6 | Trigger button | right, set back | pin 38 (GPIO20) via R15 | GND | — | — | — |
| J8 | UART reader 1, ttyAMA4 | bottom | pin 21 (GPIO9, Pi RX) via R12 | pin 24 (GPIO8, Pi TX) | +5V | GND | EN: pin 29 (GPIO5) via R4 |
| J7 | UART reader 2, ttyAMA5 | bottom | pin 33 (GPIO13, Pi RX) via R13 | pin 32 (GPIO12, Pi TX) | +5V | GND | EN: pin 31 (GPIO6) via R5 |
| J11 | Active piezo buzzer | bottom | pin 35 (GPIO19) | GND | — | — | — |
| J9 | 5 V input, screw terminal | bottom | **+5V** (left) | GND (right) | — | — | — |
| J10 | 5 V input, 18 AWG wire pads | top side | **+5V** (square) | GND | — | — | — |
| J12 | u.FL, GPS antenna | — | | | | | |

J7 and J8 use the same pin order, so one harness fits either: the reader's **TX goes to pin 1** and its **RX to pin 2**.

On-board: GPS on pins 8/10 (UART0), PPS on pin 7 (GPIO4), GPS reset on pin 26 (GPIO7, active low). RTC at I2C address 0x68. 3.3 V comes from pin 17.

## Stacking

- **Any position works.** Use 11 mm standoffs between boards: the screw terminal may be up to 9 mm tall. J1's pins still go about 5.9 mm into the next board's socket at that spacing.
- Wire J9 before fitting a board on top, because its screws face up.
- **Pins other boards must not use:** GPIO 2–9, 12–16 and 18–21. GPIO 2 and 3 (I2C) can be shared if addresses don't clash. GPIO 10, 11, 17 and 22–27 are free.
- **SPI HATs won't work**: J8 and the GPS reset use SPI0 pins.

## GPS antenna

Made for a **28 dB, 3–5 V active antenna with an SMA plug**, through a u.FL-to-SMA adapter on J12.

| Antenna gain (after cable loss) | R10 | R9, R11 |
|---|---|---|
| 17–28 dB (default) | 91 Ω | 82 Ω |
| Below 17 dB | 0 Ω | leave off |

- The pad brings 28 dB down to about 16 dB. The effect on sensitivity is small, about 0.1–0.4 dB of noise figure, because the antenna's own amplifier comes first.
- The antenna gets 3.3 V through R8 (22 Ω), about 3.1 V at 10 mA. A shorted cable draws about 150 mA, which R8 is rated for, so it must be a 0.5 W part.
- Keep the antenna away from the RFID reader antennas. Quectel recommends an antenna with a SAW filter ahead of its amplifier.

## Reader harness notes (J7 / J8)

Pin 5 (EN) is a plain 3.3 V GPIO output through a 1 kΩ resistor. The reader's driver can set it high or low. Or the harness can leave cavity 5 empty and handle the reader's enable pin itself, for example by tying it to the level that keeps the reader running. Use 5-pin XHP-5 housings on these two connectors.

**What the EN line does at boot:** until something configures them, GPIO5 and GPIO6 are inputs with the Pi's weak **pull-up** (GPIO0–8 default high; GPIO9–27 default low). So EN sits weakly high from power-on until your driver takes over. To pin the level early in boot without a driver, add one of these to `config.txt`:
```
# drive both EN lines high at boot
gpio=5,6=op,dh
# or drive both EN lines low at boot
gpio=5,6=op,dl
```
From user space: `pinctrl set 5 op dh` / `pinctrl set 5 op dl` (or `gpioset` from libgpiod).

Some readers, the TSL 3417 among them, treat a floating enable as **off**, so the weak boot pull-up isn't guaranteed to turn them on. If the reader's enable is wired to XH pin 5 and the driver doesn't set the pin, drive that GPIO high at boot: `gpio=5=op,dh` for J8 or `gpio=6=op,dh` for J7.

| Reader | Enable pin on the reader | Harness |
|---|---|---|
| ThingMagic **M6e** (full-size, 15-pin) | SHUTDOWN: pull **low** to run | Either wire SHUTDOWN to EN and have the driver drive it **low** (the boot pull-up keeps the module shut down until then), or tie SHUTDOWN to GND in the harness and leave EN empty. Connect **both** of the module's 5 V and GND pins. Leave RESET open. Peak current is ~1.4–1.5 A at full RF power. |
| ThingMagic **M6e-Nano** | ENABLE: high or unconnected = run | Wire to EN (driver drives low to power down), or leave open. Its UART is 3.3 V, which matches the Pi. |
| ThingMagic **M7e-Hecto** | EN: can be left unconnected | Wire to EN (driver drives low to power down), or leave open. Check the M7e datasheet for EN polarity before driving it. |
| TSL **3417** | ENABLE (module pin 5): active **high**. Above 2 V runs; GND or floating shuts it down (under 3.5 µA). Tolerant to 15 V, and a 3.3 V GPIO is enough to drive it | **Always on:** tie module pin 5 to its +VDCIN pins (1–4) in the harness and leave XH pin 5 empty. **Driver-controlled:** wire module pin 5 to XH pin 5 and drive the GPIO high to run. Don't do both, or 5 V feeds back into the Pi pin. Leaving the enable unconnected keeps the module **off**. Full wiring is below. |
| Chafon **MU914** | EN (pin 14): active **high**, 3.3 V level | Wire EN to XH pin 5 and drive the GPIO high to run (`gpio=5=op,dh` for J8, `gpio=6=op,dh` for J7). **Don't tie EN to +5 V**: Chafon gives its logic high as 2–3.3 V. The UART is 3.3 V TTL at 115200 baud: module pin 10 (TXD) to XH pin 1, pin 9 (RXD) to XH pin 2. Power pins 3–4 take up to 5.5 V, so XH pin 3 (+5 V) is fine; GND is pins 1–2. The module has a 15-pin, 1.25 mm header. NRST (pin 15) is an active-low reset; Chafon's page doesn't say whether it has an internal pull-up, so check before leaving it open. |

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
- The module draws up to 2.0 A from +VDCIN (the figure varies with supply voltage), so allow about 10 W per reader at 5 V. See **Power notes**.
- The guide's absolute-maximum table numbers ENABLE as pin 4 and VDCIN as pins 1–3. Its pin table, colour coding and text all say VDCIN is 1–4 and ENABLE is 5, so pin 5 is almost certainly right, but confirm with TSL before building a batch of harnesses.

**UART logic levels.** All five readers above have 3.3 V UARTs at the module pins, so J7/J8 connect to them directly; the Pi's RX pins must never see more than 3.3 V. Breakout boards can change that: SparkFun's M6e-Nano "Simultaneous RFID Reader" board shifts the UART up to its 5 V supply (TXB0104), so its TX would drive 5 V into the Pi. Use the bare module, or rework that board, for J7/J8. Before connecting any new reader or breakout, power it and measure its TX pin while idle: it must read 3.3 V or less.

The board also puts 1 kΩ in series with both reader RX lines (R12, R13), so a reader that drives 5 V by mistake pushes only about 1 mA into the Pi. The 1 kΩ resistors protect the GPIOs from a mis-wired harness. They aren't level shifters: if a reader's enable pin is pulled up to 5 V internally, about 1 mA flows into the Pi pin's protection diode. That won't damage it quickly, but avoid it as a permanent arrangement.

## Build options

| Feature | Parts | Pi OS setup |
|---|---|---|
| **Base** (always) | J1, J9 or J10, Q3, D4, C1, D2, R16 | — |
| I2C LCD | J2, Q1, Q2, R6, R7 | `dtparam=i2c_arm=on` |
| INA237 voltmeter | J3 | `dtparam=i2c_arm=on` |
| Start button + Reading LED | J4, R1, R14 | `gpio=21=ip,pu` |
| Trigger button | J6, R15 | `gpio=20=ip,pu` |
| PWM fan | J5, R2 | `dtoverlay=pwm-gpio-fan,fan_gpio=18` |
| Buzzer | J11 | — |
| UART reader 1 | J8, R12; R4 if EN is used | `dtoverlay=uart4` |
| UART reader 2 | J7, R13; R5 if EN is used | `dtoverlay=uart5` |
| Real-time clock | U4, C5, BT1 + CR1220 | `dtoverlay=i2c-rtc,ds3231` |
| GPS | U3, C2, C3, C6–C9, L1, R3, R8–R11, D1, D3, J12 | `disable-bt`, `pps-gpio`, serial console off |

R12–R15 are in series with their signals: a feature doesn't work without its resistor. **Q3 is needed in every build.** Without it no 5 V reaches the board.

**With an Adafruit Ultimate GPS HAT (#2324):** leave off all the GPS parts above and stack that HAT on top, because its patch antenna needs open sky. Never fit both: they would drive the same Pi pins. The `with-Adafruit-GPS-HAT` package has the BOM for this. The Adafruit HAT stays at 9600 baud.

The full parts list, with part numbers, is in the assembly package BOM.

## Parts cost

The full build is about **$31.35 per board**, or **$627** for 20.

Prices are for a 20-board build, checked 2 and 21 December 2026; small resistors and capacitors are estimates. This excludes the PCB, coin cell, standoffs, antenna and u.FL adapter.

Stock to watch: Digi-Key showed 306 LC76GABMD. If the SI4497DY is short, the SI4459ADY has the same pinout.

## Raspberry Pi OS config

**`setup.sh` does all of this except the reader UARTs (uart4 / uart5) and the optional button pull-ups.** Choose **Quectel LC76G** when it asks which GPS is fitted, or **Adafruit / PA1616D** with an Adafruit GPS HAT on top. The rest of this section, and the next two, are for setting a unit up by hand or checking it. See also [Prepping the Raspberry Pi](https://github.com/PikaTimer/PikaReader4Pi/wiki/Prepping-the-Raspberry-PI).

`/boot/firmware/config.txt`:
```
dtparam=i2c_arm=on
enable_uart=1
# Full UART (ttyAMA0, pins 8/10) for the GPS
dtoverlay=disable-bt
# GPS PPS -> /dev/pps0
dtoverlay=pps-gpio,gpiopin=4
# DS3231 -> /dev/rtc0
dtoverlay=i2c-rtc,ds3231
# GPIO8/9 -> ttyAMA4 (J8)
dtoverlay=uart4
# GPIO12/13 -> ttyAMA5 (J7)
dtoverlay=uart5
# PWM fan on GPIO18, speed set from the CPU temperature
dtoverlay=pwm-gpio-fan,fan_gpio=18
# Optional: button pull-ups from power-on (PikaReader4Pi turns them on when it starts)
gpio=20,21=ip,pu
```
- Remove `console=serial0,115200` from `/boot/firmware/cmdline.txt`, and run `sudo systemctl disable hciuart`.
- The GPS sends NMEA at **115200 baud** on `/dev/serial0` (`/dev/ttyAMA0`). gpsd detects this by itself. Change any code that opens the port at 9600.
- To reset the GPS (recovery only, not needed at boot), pull GPIO7 low for at least 100 ms, then release it: `pinctrl set 7 op dl; sleep 0.2; pinctrl set 7 ip pn`. The module has its own pull-up to 1.8 V. The pin accepts up to 3.6 V, so the Pi's weak pull-up at power-on is safe.
- `disable-bt` turns off Bluetooth.

## PPS and time sync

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
- **Units that only ever have GPS and the RTC:** nothing in the field will outvote a wrong second, so measure the offset on the bench, with internet, before the unit ships. The RTC can't be relied on to catch it: after 5 days off, a unit can start up to about 1.4 s out, so a correction near 1 s can be normal.
- **Each time out,** let the unit run with a fix for at least 15 minutes at some point. `rtcsync` copies the time to the RTC every 11 minutes, so pulling the power loses nothing after that.
- **Before a race**, have the software run `chronyc waitsync 30 0.01`. It waits up to 5 minutes for the clock to be within 10 ms, so the clock doesn't step after the start. If it times out (indoors, no internet), the unit is on RTC time.
- **Cold start:** a GPS can report UTC a few seconds wrong until it has the current leap-second count, which satellites send every 12.5 minutes. This GPS always starts cold, so compare it with internet time in the first minutes after power-on, on the first board.

## Clock behaviour without GPS

The DS3231SN is specified at ±2 ppm from 0 to 40 °C, so a week powered off costs **at most about 1.2 seconds**, usually less. At start-up the Pi takes its time from the RTC, then corrects it when the GPS gets a fix.

**How these units are used:** off for about 5 days at a time, and switched off by pulling the power. There is no clean shutdown. That means:
- **Remove `fake-hwclock`** (`sudo apt remove fake-hwclock`). It saves the time hourly and at shutdown, and can put that old time back at boot, over the RTC's. Raspberry Pi OS Trixie images no longer include it; Bookworm and upgraded systems may.
- **Read the RTC precisely at boot.** The kernel reads whole seconds and adds half a second as a guess, so it can be 0.5 s out. `hwclock` waits for the second to change. `setup.sh` installs `/etc/udev/rules.d/85-pikareader-rtc.rules`, which runs it as soon as the RTC's driver loads:
  ```
  ACTION=="add", SUBSYSTEM=="rtc", KERNEL=="rtc0", RUN+="/usr/sbin/hwclock --rtc=/dev/%k --hctosys"
  ```
  If `hwclock` is missing, install `util-linux-extra`.
- **Expected error before a GPS fix, after 5 days off:** up to 0.86 s of drift, plus up to 0.5 s without the `hwclock` step.
- **Don't reset the GPS at boot.** It starts by itself when power is applied and searches for satellites while the Pi boots, so a reset would throw that head start away. Keep GPIO7 for recovery: if the GPS sends no messages at all (no fix is normal indoors), reset it, or unplug the unit for a few seconds. The likely cause would be a very quick unplug and replug: Quectel wants the supply below 0.1 V for at least 1 s before a restart.
- **Test it:** with no network and no antenna, pull the power for 10 minutes, boot, and compare `date` with a phone.
- **Files:** losing the last 5 to 10 seconds of data is acceptable, because the user has finished collecting by the time power is pulled. Full journaling meets that: with `data=journal`, everything is written about every 5 s. Check it with `grep data= /proc/fs/ext4/*/options`. If it says `data=ordered` (the default), up to about 35 s can be lost. Either turn on `data=journal` (`setup.sh` offers this, with `commit=1`), or put `vm.dirty_expire_centisecs=500` in `/etc/sysctl.d/90-writeback.conf`, which brings it to about 10 s.
- **No power hold-up** (decided 22 December 2026, to keep the unit simple).

The GPS always starts cold after power-off, because it doesn't use the coin cell. Expect about half a minute to a first fix in open sky.

**Coin cell life, unpowered** (CR1220, 35–40 mAh; the cell isn't used while the board has power):

| What the cell feeds | Current | Life |
|---|---|---|
| **CR1220, DS3231 only** (this board) | 0.84 µA typical, 3.0 µA maximum | **about 5 years typical, 1.3 years worst case** |
| **CR1225, DS3231 only** (48 mAh, same holder) | same | **about 6.5 years typical, 1.8 years worst case** |
| Adafruit boards with the MTK3339 GPS | 7 µA | about 240 days (Adafruit's figure) |
| Not used: DS3231 + LC76G | about 14 µA | 3.5 to 4 months at best |

**Recommended: fit a CR1225 and change it once a year.** The CR1225 is the largest cell the Keystone 3000 holder takes: same 12.5 mm diameter, 2.5 mm thick. No board change is needed.

**CR2032 for both the RTC and the GPS (decided against, 22 December 2026, because units are off about 5 days at a time and the power is pulled):**
- **Life (225 mAh):** 19 to 22 months if the GPS gets `$PAIR650,0*25` before every power-off. If power is simply pulled, the GPS draws about 30 µA and the cell lasts 9 to 10 months, so a yearly change isn't safe.
- **Benefit:** small. After more than about 3 days off, the stored orbit data is out of date and a warm start takes 25 s against 28 s cold.
- **Fit, top side:** no. With a Keystone 3034 (23.1 mm across the tabs, 4.1 mm tall), there is no position where the cell can slide out without moving the connectors.
- **Fit, bottom side:** yes, with 5 or 6 nets re-routed. The HAT has to come off the Pi to change the cell, and about 6.9 mm is left between the holder and the Pi's board for its chips and any heatsink.
- **Also needed:** two diodes, so V_BCKP runs from 3.3 V while powered. It draws about 130 µA then, which would empty the cell. With the cell fitted, a power cycle no longer resets a hung GPS; use GPIO7.

## Power notes

- The board powers the Pi through header pins 2 and 4. **Don't also plug in USB-C.** Q3 blocks a reversed supply, but not current flowing back out of the board.
- **There is no fuse on the board.** Fuse the supply lead.
- **J9 is for loads up to about 3 A.** It takes 20–26 AWG wire. The KF120 maker rates it at 6 A, but one seller lists only 2.5 A. Above 3 A, use J10 with 18 AWG wire.
- A TSL 3417 can draw 2.0 A and a Pi 4B up to 3 A, so use J10 with any TSL. For two TSLs use a 5 V supply of at least 35 W.
- D4 protects against short surges, not a wrong supply. A 12 V supply on J9 will damage the board and the Pi.
- **Pi GPIO is 3.3 V only.** J2 is level-shifted for 5 V devices; J3 is on the 3.3 V bus. Reader signal lines must be 3.3 V.
- GPIO8/9 (J8) and GPIO7 (GPS reset) are SPI0 pins, so keep SPI0 disabled.
- J11: use an active **piezo** buzzer drawing 10 mA or less at 3.3 V. J5: leave the fan's tach wire unconnected.

## Assembly

**Stencil** (added 22 December 2026): use the one for your build. The no-GPS stencil leaves the pads of the 16 GPS parts closed. The `.GTP` in the Gerber zip is for the full build only. Top side only, openings 1:1 with the pads, 0.12 mm (5 mil) steel suggested. Quectel allows the GPS module one reflow, with a 235–246 °C peak. Its separate stencil guide wasn't available to check against.

1. **SMT first:** U3 with hot air or a hot plate and paste. Its dot (pin 1) is at the **upper right**. The 18 edge pads can be reached with an iron, but the FIX LED pin is underneath, so an iron alone leaves the FIX LED dead.
2. Then U4, Q3 (dot at the **lower right**), Q1/Q2, D4, C1, the 0805 and 0603 parts, J12 and BT1. Solder only BT1's two tabs. The round pad under the cell is its negative contact: keep solder and flux off it.
3. Then the JST connectors and J9 (wire entry towards the edge), with J1 on the **bottom**. Don't trim J1's pins.
4. Insert the CR1225 (or CR1220) from the right, **+ facing up**.

## First-board checks

1. Open the project in KiCad, press B, and run DRC and ERC.
2. Before connecting a Pi, feed 5 V from a current-limited supply: the PWR LED lights. Then swap the leads: nothing should light and no current should flow.
3. Fit it on a Pi 4B and plug in J4 and J6. They should clear the USB jacks by about 3.5 mm.
4. Check the terminal block's height and pin position against the board before ordering a batch.
5. With the antenna in open sky, check for a fix. **Then repeat with both RFID readers transmitting at full power.** This is the main thing the design can't prove on paper.
6. Remove power for a week and check the clock.

## Ordering at OSH Park

Upload `PikaReader4Pi_HAT_v3.0_gerbers.zip`. The board is about 5.69 sq in: a prototype set of 3 is about $28, and 20 boards on the medium run about $114.

## Design rules used

- Signals 0.30 mm; 3.3 V and VBAT 0.4 mm. Clearance at least 0.20 mm (OSH Park minimum 0.152 mm). Vias 0.8/0.4 mm, tented.
- Bottom layer is a solid ground plane with 0.30 mm clearance.
- Antenna line about 0.95 mm wide and 15 mm long including its parts; other nets keep 0.8 mm or more away on both layers.
- Finished drills: 0.4, 1.0, 1.1 (J9), 1.3 (J10) and 2.75 mm (mounting holes, unplated).
