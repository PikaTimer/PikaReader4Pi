# GPIO Wiring

This page covers the connections between the Raspberry Pi's 40-pin GPIO header and the LCD, the INA237 battery monitor, the buttons, the reading LED, the buzzer and the fan's PWM wire. The battery and 5V power wiring are covered in [Power Wiring](Power-Wiring).

It covers what goes on which pin first, then three ways to make the connections (see [Making the connections](#making-the-connections)).

## What connects where
* **LCD**: 5V power (pin 4), I2C SDA (pin 3), I2C SCL (pin 5) and Ground. The LCD needs 5V for a readable display.
* **INA237**: **3.3V power** (pin 1 or pin 17), I2C SDA (pin 3), I2C SCL (pin 5) and Ground. The Pi's I2C pins are 3.3V only, and the board's I2C pull-up resistors go to its supply pin, so powering it from 3.3V keeps the bus at 3.3V. This only powers the chip itself: it still measures the battery voltage (up to 85V) on its Vin+/Vin- terminals (see [Power Wiring](Power-Wiring)).
* The LCD and the INA237 share the I2C bus with the RTC. Many I2C LCD backpacks have pull-up resistors to their 5V supply. With Options A and B below, if `i2cdetect` or the other I2C devices misbehave, remove them and rely on the Pi's own pull-ups to 3.3V. This doesn't apply to the custom HAT (Option C), because its LCD connector is level-shifted.
* **Buttons**: wire each button between its GPIO pin and Ground. PikaReader4Pi turns on the Pi's internal pull-up resistors, so no resistors are needed. A pressed button pulls the pin low.
* **Reading LED** (the LED in the start/stop button): LED + to pin 36, LED - to Ground. It lights while the readers are reading. The reference switch (Adafruit #560) has a built-in resistor whose value isn't published, and it works fine wired directly to the pin. **Check yours before you connect it to the Pi**, for example by measuring the LED current at 3.3V with a meter. A GPIO pin should not supply more than about 8 mA. If it draws more than that, or your switch has no built-in resistor, add a 220-330 Ω resistor in series with the LED.
* **Buzzer** (active piezo, drawing no more than about 10 mA at 3.3V): + to pin 35, - to Ground.
* **PWM fan** (4-wire fans only): the fan's PWM (control) wire to pin 12 (GPIO 18). The fan's power comes from the 5V converter.

## Pin assignments
Unused GPIO pins are not shown.

| Physical Pin | Logical (BCM) | Signal / Name |     Function / Description     | PikaReader4Pi Use | Config setting |
|:------------:|:-------------:|:-------------:|:------------------------------:|-------------------|----------------|
|            1 | —             | 3.3V Power    | 3.3V DC Power Output           | INA237 power (hand wired) |        |
|            2 | —             | 5V Power      | 5V DC Power (from USB-C input) | 5v in from converter |             |
|            3 | GPIO 2        | GPIO 2        | I2C1 SDA (Data)                | I2C SDA (LCD, INA237, RTC) |       |
|            4 | —             | 5V Power      | 5V DC Power                    | LCD power         |                |
|            5 | GPIO 3        | GPIO 3        | I2C1 SCL (Clock)               | I2C SCL (LCD, INA237, RTC) |       |
|            6 | —             | Ground        | Ground (GND)                   | Ground from converter |            |
|            7 | GPIO 4        | GPIO 4        | General Purpose I/O            | PPS for GPS       |                |
|            8 | GPIO 14       | GPIO 14       | UART0 TXD (Transmit)           | GPS (uart0 tx)    |                |
|            9 | —             | Ground        | Ground (GND)                   | INA237 ground     |                |
|           10 | GPIO 15       | GPIO 15       | UART0 RXD (Receive)            | GPS (uart0 rx)    |                |
|           12 | GPIO 18       | GPIO 18       | PWM0 / General Purpose         | PWM fan control wire (optional, set by overlay) |  |
|           14 | —             | Ground        | Ground (GND)                   |                   |                |
|           17 | —             | 3.3V Power    | 3.3V DC Power Output           | GPS, RTC and INA237 power on the custom HAT |  |
|           20 | —             | Ground        | Ground (GND)                   |                   |                |
|           21 | GPIO 9        | GPIO 9        | SPI0 MISO                      | /dev/ttyAMA4 (reserved) |          |
|           24 | GPIO 8        | GPIO 8        | SPI0 CE0_N                     | /dev/ttyAMA4 (reserved) |          |
|           25 | —             | Ground        | Ground (GND)                   |                   |                |
|           27 | —             | ID_SD         | EEPROM Data (Reserved)         |                   |                |
|           28 | —             | ID_SC         | EEPROM Clock (Reserved)        |                   |                |
|           29 | GPIO 5        | GPIO 5        | General Purpose I/O            | Reader enable for ttyAMA4 (reserved) |  |
|           30 | —             | Ground        | Ground (GND)                   |                   |                |
|           31 | GPIO 6        | GPIO 6        | General Purpose I/O            | Reader enable for ttyAMA5 (reserved) |  |
|           32 | GPIO 12       | GPIO 12       | PWM0 / General Purpose         | /dev/ttyAMA5 (reserved) |          |
|           33 | GPIO 13       | GPIO 13       | PWM1 / General Purpose         | /dev/ttyAMA5 (reserved) |          |
|           34 | —             | Ground        | Ground (GND)                   |                   |                |
|           35 | GPIO 19       | GPIO 19       | SPI1 MISO / PWM1               | Buzzer            | `buzzer_pwm = 35` |
|           36 | GPIO 16       | GPIO 16       | General Purpose I/O            | Reading LED       | `reading_led = 36` |
|           38 | GPIO 20       | GPIO 20       | General Purpose I/O            | Trigger Button    | `trigger_button = 38` |
|           39 | —             | Ground        | Ground (GND)                   |                   |                |
|           40 | GPIO 21       | GPIO 21       | General Purpose I/O            | Start/Stop Button | `start_button = 40` |

GPIO 5, 6, 8, 9, 12 and 13 (ttyAMA4, ttyAMA5 and their enable lines) are reserved for future TTL based reader connectivity.

### Using different pins
The pin assignments are set in the `[GPIO]` table of `~/.PikaReader4Pi.cfg` (see [Install / Configure PikaReader4Pi](Install-Configure-PikaReader4Pi)). By default they are **physical header pin numbers**, as in the "Physical Pin" column above. To use BCM GPIO numbers (the "Logical" column) instead, set `pin_numbering = "bcm"`. If a pin isn't a usable GPIO, the LCD shows "GPIO Error" and the reason, and PikaReader4Pi exits.

## Making the connections
The GPS hat and the RTC also sit on the GPIO header, so the button, LCD and sensor wires have to share it with them. There are three ways to do this:

| | A: Pi-EzConnect HAT | B: Connectors on the GPS hat | C: Custom PikaReader4Pi HAT |
|---|---|---|---|
| Soldering | None | Through-hole connectors and jumper wires | None to a lot, depending on the build |
| Wiring to the parts | Bare wires in screw terminals | Plug-in JST-XH harnesses | Plug-in JST-XH harnesses |
| Boards on the Pi | 3 (EzConnect, GPS hat, RTC) | 2 (GPS hat, RTC) | 1 (with GPS and RTC on the board) |
| Best for | Prototypes, first builds | A few units built by hand | Several units, the neatest build |

All three use the same pins (see the table above), so PikaReader4Pi and the Pi OS setup in [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI) are the same for all of them.

### Option A: Pi-EzConnect HAT + Adafruit GPS HAT + RTC
The [Adafruit Pi-EzConnect HAT](https://www.adafruit.com/product/2711) breaks every header pin out to a labelled screw terminal, so nothing needs soldering. The stack, from the bottom up:
1. **Raspberry Pi**
2. **Pi-EzConnect HAT**, on a [GPIO stacking header](https://www.adafruit.com/product/2223) so the header pins pass through to the board above.
3. **Adafruit Ultimate GPS HAT** ([#2324](https://www.adafruit.com/product/2324)), also on a stacking header. It goes above the EzConnect, so its antenna has a view of the sky.
4. **PiRTC** ([#4282](https://www.adafruit.com/product/4282)) on top, plugged onto the GPS hat's header pins.

Wire the LCD, INA237, buttons, LED, buzzer and fan PWM wire into the EzConnect's screw terminals, following the pin table. Do this **before** you stack the GPS hat on top, because the hat covers most of the terminals. Use ferrules or tinned wire ends, and give the wires some strain relief so they can't work loose in the case.

The downsides are the height of the three-board stack, and that every change means unstacking it.

### Option B: Connectors in the GPS HAT's prototype area
Solder right-angle JST-XH headers (e.g. JST S2B/S3B/S4B-XH-A) into the prototype area of the Adafruit Ultimate GPS HAT. Then run short jumper wires on the board from each connector pin to the matching header pin. Each part then gets a crimped JST-XH harness that plugs in, which makes the unit much easier to assemble and service. JST-XH's 2.5 mm pitch fits the prototype area's 0.1" (2.54 mm) holes for connectors this size.

Use the same pinout as the custom HAT (Option C), so harnesses fit either kind of unit:

| Connector | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
|---|---|---|---|---|
| LCD | SDA (pin 3) | SCL (pin 5) | 5V | GND |
| INA237 | SDA (pin 3) | SCL (pin 5) | **3.3V** | GND |
| Start button + LED | Button (pin 40) | GND | LED + (pin 36, through a resistor if needed) | GND |
| PWM fan (optional) | 5V | GND | PWM (pin 12) | — |
| Trigger button | Button (pin 38) | GND | — | — |
| Buzzer | + (pin 35) | GND | — | — |

The PiRTC still plugs on top of the GPS hat, so keep the connectors clear of its footprint, and plan the layout before you solder. If they don't all fit, the I2C devices (LCD and INA237) can share one connector, or come off the board on a short pigtail.

You'll also need a JST-XH crimp tool, housings and crimp contacts for the harnesses (assortment kits are cheap).

### Option C: Custom PikaReader4Pi HAT
<img width="400" alt="PikaReader4Pi HAT v2.5, top view" src="images/pikareader4pi-hat-v2.5-top.png" /> <img width="400" alt="PikaReader4Pi HAT v2.5, bottom view" src="images/pikareader4pi-hat-v2.5-bottom.png" />

*HAT v2.5, top and bottom. The table on the underside lists what each connector is for.*

The PikaReader4Pi HAT is a 2-layer, standard size Raspberry Pi HAT. It breaks the GPIO out to right-angle JST-XH connectors, and it can also carry the GPS module and the RTC, so one board replaces all three of Option A. Its LCD connector has a built-in 3.3V/5V level shifter, so a standard 5V I2C LCD backpack plugs straight in, with no changes. The design files are in the [`assets` directory](https://github.com/PikaTimer/PikaReader4Pi/tree/main/assets) of the PikaReader4Pi repository:

| File | Use |
|---|---|
| `PikaReader4Pi_HAT_v2.5_gerbers.zip` | Upload this to [OSH Park](https://oshpark.com) or any other PCB fab |
| `PikaReader4Pi_HAT_v2.5_assembly_package.zip` | For an assembly service: Gerbers, BOM with part numbers, pick-and-place file, assembly drawing and notes, for each of two builds |
| `PikaReader4Pi_HAT_v2.5_kicad_project.zip` | KiCad schematic and board, and the scripts that generated them |
| `preview_top.png`, `preview_bottom.png` | Renders of the board, made from the Gerbers |
| `README.md` | The full HAT documentation: parts list by feature, assembly order, mechanical notes and reader harness notes |

**Ordering:** upload the Gerber zip to OSH Park and check the layer previews. The board is about 5.7 sq in. At the time of writing that is about $28 for 3 prototype boards, or about $114 for 20 as a medium run. Any other fab that takes standard Gerbers (2 layers, 1.6 mm, 1 oz copper) works too.

**Builds.** Each feature on the board is independent. Leave its parts off and the rest still works.
* **Full build**: the connectors plus the on-board GPS (CDTop PA1616D, the module Adafruit's GPS HAT uses) and DS3231 RTC, with one CR1220 cell backing up both. Nothing stacks on top. The GPS module needs hot air or a hot plate to solder. An assembly service can fit it, and the assembly package's `full` folder is set up for that.
* **With an Adafruit GPS HAT you already have**: leave the on-board GPS parts off, keep the RTC, fit the 40-pin socket as a stacking header, and stack the GPS HAT on top. **Never fit the on-board GPS module with a GPS HAT on top**: both would drive the same pins. The assembly package's `with-Adafruit-GPS-HAT` folder covers this build.
* **Connectors only**: leave off the GPS and RTC parts. Everything left can be soldered with an iron, including the LCD level shifter's two SOT-23 transistors and two 0805 resistors. Use the PiRTC on top (on a stacking header), or the Adafruit GPS HAT and PiRTC as in Option A.

**Connectors** (JST-XH, pin 1 = square pad):

| Connector | Part | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
|---|---|---|---|---|---|
| J2 | LCD | SDA (5V, level-shifted) | SCL (5V, level-shifted) | +5V | GND |
| J3 | INA237 | SDA | SCL | +3.3V | GND |
| J4 | Start button + reading LED | Button (pin 40) | GND | LED + (pin 36, through R1) | GND |
| J5 | PWM fan | +5V | GND | PWM (pin 12) | — |
| J6 | Trigger button | Button (pin 38) | GND | — | — |
| J11 | Buzzer | + (pin 35) | GND | — | — |
| J9 | 5V power input | +5V | GND | — | — |
| J10 | Heavy 5V power input (18 AWG wire pads) | +5V | GND | — | — |
| J12 | u.FL socket for an external active GPS antenna (full build) | | | | |
| J7, J8 | UART reader connectors (reserved for future TTL readers) | | | | |

Notes:
* **J2 (LCD) is level-shifted**: its I2C lines run at 5V through two transistors, so the LCD backpack's own pull-up resistors can stay fitted. The Pi's I2C bus, the RTC and J3 (INA237) stay at 3.3V. Don't plug a device with pull-ups to 5V into J3; use J2 for that.
* **R1** sets the reading LED's current: 330 Ω by default. If your switch's LED has its own resistor (see above), you can fit 0 Ω or a wire link instead.
* **Power**: the HAT powers the Pi through the header, from J9 or J10 (see [Power Wiring](Power-Wiring)). Don't plug in USB-C at the same time. There is no reverse-polarity protection.
* **GPS sky view**: in the full build, the GPS module's patch antenna is on the HAT. It needs a non-metal lid and open sky above it. Otherwise use an active antenna on J12.
* **Pi OS setup**: the on-board GPS and RTC use the same pins and overlays as the Adafruit boards, so [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI) applies unchanged. A PWM fan on J5 uses the same `pwm-gpio-fan` overlay described there.
* See the HAT's `README.md` for the parts list by feature, assembly order, coin cell orientation and access, and the reader connector pinouts.
