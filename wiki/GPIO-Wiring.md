# GPIO Wiring

This page covers the connections between the Raspberry Pi's 40-pin GPIO header and the LCD, the INA237 battery monitor, the buttons, the reading LED, the buzzer, the fan's PWM wire and any [UART reader modules](#uart-reader-modules). The battery and 5V power wiring are covered in [Power Wiring](Power-Wiring).

It covers what goes on which pin first, then three ways to make the connections (see [Making the connections](#making-the-connections)).

## What connects where
* **LCD**: 5V power (pin 4), I2C SDA (pin 3), I2C SCL (pin 5) and Ground. The LCD needs 5V for a readable display.
* **INA237**: **3.3V power** (pin 1 or pin 17), I2C SDA (pin 3), I2C SCL (pin 5) and Ground. The Pi's I2C pins are 3.3V only, and the board's I2C pull-up resistors go to its supply pin, so powering it from 3.3V keeps the bus at 3.3V. This only powers the chip itself: it still measures the battery voltage (up to 85V) on its Vin+/Vin- terminals (see [Power Wiring](Power-Wiring)).
* The LCD and the INA237 share the I2C bus with the RTC. Many I2C LCD backpacks have pull-up resistors to their 5V supply. With Options A and B below, if `i2cdetect` or the other I2C devices misbehave, remove them and rely on the Pi's own pull-ups to 3.3V. This doesn't apply to the custom HAT (Option C), because its LCD connector is level-shifted.
* **Buttons**: wire each button between its GPIO pin and Ground. PikaReader4Pi turns on the Pi's internal pull-up resistors, so no resistors are needed. A pressed button pulls the pin low.
* **Reading LED** (the LED in the start/stop button): LED + to pin 36, LED - to Ground. It lights while the readers are reading. The reference switch (Adafruit #560) has a built-in resistor whose value isn't published, and it works fine wired directly to the pin. **Check yours before you connect it to the Pi**, for example by measuring the LED current at 3.3V with a meter. A GPIO pin should not supply more than about 8 mA. If it draws more than that, or your switch has no built-in resistor, add a 220-330 Ω resistor in series with the LED.
* **Buzzer** (active piezo, drawing no more than about 10 mA at 3.3V): + to pin 35, - to Ground.
* **PWM fan** (4-wire fans only): the fan's PWM (control) wire to pin 12 (GPIO 18). The fan's power comes from the 5V converter.
* **UART reader modules** (optional, experimental): RFID modules that connect to a serial port of the Pi. They have rules of their own: see [UART reader modules](#uart-reader-modules).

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
|           21 | GPIO 9        | GPIO 9        | SPI0 MISO                      | UART reader on J8 (Pi RX) |        |
|           24 | GPIO 8        | GPIO 8        | SPI0 CE0_N                     | UART reader on J8 (Pi TX) |        |
|           25 | —             | Ground        | Ground (GND)                   |                   |                |
|           26 | GPIO 7        | GPIO 7        | SPI0 CE1_N                     | GPS reset, for recovery (only the custom HAT's on-board GPS) | |
|           27 | —             | ID_SD         | EEPROM Data (Reserved)         |                   |                |
|           28 | —             | ID_SC         | EEPROM Clock (Reserved)        |                   |                |
|           29 | GPIO 5        | GPIO 5        | General Purpose I/O            | UART reader on J8: enable (few modules use it) |  |
|           30 | —             | Ground        | Ground (GND)                   |                   |                |
|           31 | GPIO 6        | GPIO 6        | General Purpose I/O            | UART reader on J7: enable (few modules use it) |  |
|           32 | GPIO 12       | GPIO 12       | PWM0 / General Purpose         | UART reader on J7 (Pi TX) |        |
|           33 | GPIO 13       | GPIO 13       | PWM1 / General Purpose         | UART reader on J7 (Pi RX) |        |
|           34 | —             | Ground        | Ground (GND)                   |                   |                |
|           35 | GPIO 19       | GPIO 19       | SPI1 MISO / PWM1               | Buzzer            | `buzzer_pwm = 35` |
|           36 | GPIO 16       | GPIO 16       | General Purpose I/O            | Reading LED       | `reading_led = 36` |
|           38 | GPIO 20       | GPIO 20       | General Purpose I/O            | Trigger Button    | `trigger_button = 38` |
|           39 | —             | Ground        | Ground (GND)                   |                   |                |
|           40 | GPIO 21       | GPIO 21       | General Purpose I/O            | Start/Stop Button | `start_button = 40` |

GPIO 5, 6, 8, 9, 12 and 13 are only used by [UART reader modules](#uart-reader-modules). J7 and J8 are the custom HAT's names for the two connections, and this wiki uses them for hand wiring too. Keep these pins free if you might add a module later.

### Using different pins
The pin assignments are set in the `[GPIO]` table of `~/.PikaReader4Pi.cfg` (see [Install / Configure PikaReader4Pi](Install-Configure-PikaReader4Pi)). By default they are **physical header pin numbers**, as in the "Physical Pin" column above. To use BCM GPIO numbers (the "Logical" column) instead, set `pin_numbering = "bcm"`. If a pin isn't a usable GPIO, the LCD shows "GPIO Error" and the reason, and PikaReader4Pi exits.

## Making the connections
The GPS hat and the RTC also sit on the GPIO header, so the button, LCD and sensor wires have to share it with them. There are three ways to do this:

| | A: Pi-EzConnect HAT | B: Connectors on the GPS hat | C: Custom PikaReader4Pi HAT |
|---|---|---|---|
| Soldering | None | Through-hole connectors and jumper wires | None to a lot, depending on the build |
| Wiring to the parts | Bare wires in screw terminals | Plug-in JST-XH harnesses | Plug-in JST-XH harnesses |
| Boards on the Pi | 3 (EzConnect, GPS hat, RTC) | 2 (GPS hat, RTC) | 1, 2 or 3, depending on the [build option](#option-c-custom-pikareader4pi-hat) |
| Best for | Prototypes, first builds | A few units built by hand | Several units, the neatest build |

All three use the same pins (see the table above), so PikaReader4Pi and the Pi OS setup in [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI) are the same for all of them. The exceptions are the custom HAT's on-board GPS and RTC, which need a few settings of their own: see [Custom HAT GPS](Prepping-the-Raspberry-PI#custom-hat-gps-quectel-lc76g) and [Custom HAT RTC](Prepping-the-Raspberry-PI#custom-hat-rtc-rv-3032). A custom HAT built with connectors only has neither, so it is set up exactly like Option A.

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
<img width="400" alt="PikaReader4Pi HAT v3.2, top view" src="images/pikareader4pi-hat-v3.2-top.png" /> <img width="400" alt="PikaReader4Pi HAT v3.2, bottom view" src="images/pikareader4pi-hat-v3.2-bottom.png" />

*HAT v3.2, top and bottom. The table on the underside lists what each connector is for.*

**Status: the v3.2 design is complete, but no boards have been built yet.** Order a small prototype set first, and work through **First-board checks** in the HAT's [`README.md`](https://github.com/PikaTimer/PikaReader4Pi/blob/main/assets/README.md) before you order a batch.

The PikaReader4Pi HAT is a 2-layer, standard size HAT for the Raspberry Pi 4B. It breaks the GPIO out to right-angle JST-XH connectors, takes its 5V power through a heavier JST-VH plug, and can also carry the GPS module and the RTC, so one board can replace all three of Option A. Its LCD connector has a built-in 3.3V/5V level shifter, so a standard 5V I2C LCD backpack plugs straight in, with no changes. The design files are in the [`assets` directory](https://github.com/PikaTimer/PikaReader4Pi/tree/main/assets) of the PikaReader4Pi repository:

| File | Use |
|---|---|
| `PikaReader4Pi_HAT_v3.2_gerbers.zip` | Upload this to [OSH Park](https://oshpark.com) or any other PCB fab |
| `PikaReader4Pi_HAT_v3.2_assembly_package.zip` | For an assembly service, or to build it yourself: Gerbers, `BUILD_OPTIONS.txt`, and a folder for each of the three build options with its BOM (with part numbers), pick-and-place file, assembly drawing, notes and solder paste stencil |
| `PikaReader4Pi_HAT_v3.2_kicad_project.zip` | KiCad schematic and board, and the scripts that generated them |
| `preview_top.png`, `preview_bottom.png` | Renders of the board, made from the Gerbers |
| `README.md` | The full HAT documentation: parts by feature, assembly, GPS antenna, time sync, power and reader harness notes |

**Ordering:** upload the Gerber zip to OSH Park and check the layer previews. The board is about 5.7 sq in. At the time of writing that is about $28 for 3 prototype boards, or about $114 for 20 as a medium run. Any other fab that takes standard Gerbers (2 layers, 1.6 mm, 1 oz copper) works too. The parts cost about $20 per board for build option 1, $11 for option 2 and $8 for option 3, when you build 20.

**Build options.** The same bare board can be built three ways. Every option has the 5V protection, the power LED and the connectors in the table further down (J12 is on option 1 only):

| Build option | Folder in the assembly package | On the board | You add | GPS and RTC answers in `setup.sh` |
|---|---|---|---|---|
| **1. Full build** | `full` | Connectors, GPS and RTC | An active GPS antenna on J12 | **Quectel LC76G**, **rv3032** |
| **2. Connectors and RTC** | `with-Adafruit-GPS-HAT` | Connectors and RTC | An Adafruit GPS HAT on top | **Adafruit / PA1616D**, **rv3032** |
| **3. Connectors only** | `connectors-only` | Connectors | An Adafruit GPS HAT and a PiRTC on top | **Adafruit / PA1616D**, **ds3231** |

* **Build option 1** has the on-board GPS (Quectel LC76G) and RTC (Micro Crystal RV-3032), so nothing has to be stacked on it. The GPS has no antenna of its own (see the notes below). It is made for a solder paste stencil and a hot plate, in one pass: the GPS module and the RTC have pads underneath, and the GPS module allows only one reflow. An assembly service can also build it.
* **Build option 2** leaves off the GPS parts. The Adafruit GPS HAT goes on top, where its antenna can see the sky. The RTC still needs the hot plate. When you choose the Adafruit GPS, `setup.sh` suggests `ds3231` for the RTC: change it to `rv3032`.
* **Build option 3** also leaves off the RTC and its coin-cell holder. Put the GPS HAT on a stacking header and plug the PiRTC on top, as in Option A. You can also use another 3.3V I2C clock board, sharing J3 with the INA237. The surface-mount parts that are left can be soldered with an iron.
* **Never fit two GPSs or two RTCs.** An on-board GPS and a GPS HAT would drive the same pins, and the Pi should have only one RTC.
* **Use the stencil from your option's folder.** The paste layer in the Gerber zip is for build option 1 only.
* **Leaving off more parts:** you can also leave off the parts of any other feature you don't need, and the rest still works. The 5V input parts (J9, **Q3**, D4, C1, D2 and R16) go on every board: without Q3, no 5V reaches it. The buttons and the reader RX lines also need their series resistors (R12-R15). The HAT's `README.md` lists the parts by feature.

**Connectors** (JST-XH except J9 and J12; pin 1 = square pad):

| Connector | Part | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
|---|---|---|---|---|---|
| J2 | LCD | SDA (5V, level-shifted) | SCL (5V, level-shifted) | +5V | GND |
| J3 | INA237 | SDA | SCL | +3.3V | GND |
| J4 | Start button + reading LED | Button (pin 40) | GND | LED + (pin 36, through R1) | GND |
| J5 | PWM fan | +5V | GND | PWM (pin 12) | — |
| J6 | Trigger button | Button (pin 38) | GND | — | — |
| J11 | Buzzer | + (pin 35) | GND | — | — |
| J9 | 5V power input, **JST-VH**, up to 10 A with 16 AWG wire | +5V (upper) | GND (lower) | — | — |
| J12 | u.FL socket for the GPS antenna (build option 1) | | | | |
| J8, J7 | [UART reader modules](#uart-reader-modules) 1 and 2 (experimental), 5 pins; **pin 5 is EN: leave it empty for most modules** | Pi RX, from the module's TX | Pi TX, to the module's RX | +5V | GND |

Notes:
* **J2 (LCD) is level-shifted**: its I2C lines run at 5V through two transistors, so the LCD backpack's own pull-up resistors can stay fitted. The Pi's I2C bus, the RTC and J3 (INA237) stay at 3.3V. Don't plug a device with pull-ups to 5V into J3; use J2 for that.
* **R1** sets the reading LED's current: 330 Ω by default. If your switch's LED has its own resistor (see above), you can fit 0 Ω or a wire link instead.
* **Power**: the HAT powers the Pi through the header, from J9 on the left edge (see [Power Wiring](Power-Wiring#custom-hat-power-plug-j9) for the plug and wire). Don't plug in USB-C at the same time. The board blocks a reversed 5V supply, and the red PWR LED shows it has power. It has no fuse, and a higher voltage (e.g. 12V) will damage the board and the Pi.
* **GPS antenna** (build option 1): use a 3-5V active antenna of about 28 dB with an SMA plug, through a 50 Ω u.FL-to-SMA adapter on J12. Any extension cable must be 50 Ω too, not 75 Ω TV cable. The antenna needs a view of the sky, away from the RFID antennas. For an antenna below 17 dB, change R9-R11 as described in the HAT's `README.md`. The green FIX LED is on while the GPS has a 3D fix.
* **Coin cell** (build options 1 and 2): it backs up the on-board RTC only, and slides out at the right edge of the board, + side up. Fit a CR1225 (a CR1220 also fits) and change it every 5 years.
* **Stacking**: the HAT can go anywhere in a stack of boards, on 11 mm standoffs. J9 can be plugged in with a board on top, but its plug sticks out about 13 mm past the left edge, so leave room in the case. Boards that use SPI won't work with it, and other boards must keep off the pins it uses (listed in the HAT's `README.md`).
* **Pi OS setup**: the on-board GPS (build option 1) uses the same pins and overlay as the Adafruit GPS HAT, but needs its own NMEA offset: see [Custom HAT GPS](Prepping-the-Raspberry-PI#custom-hat-gps-quectel-lc76g). The on-board RTC (build options 1 and 2) is a different chip from the PiRTC. It has its own overlay, and **its battery backup must be turned on once per board**: see [Custom HAT RTC](Prepping-the-Raspberry-PI#custom-hat-rtc-rv-3032). `setup.sh` does all of this if you give it the answers for your build option from the table above. Build option 3 uses the standard GPS HAT and PiRTC setup. For a PWM fan on J5, see [PWM fan on pin 12](Prepping-the-Raspberry-PI#pwm-fan-on-pin-12).
* See the HAT's `README.md` for the parts list by feature, assembly order, GPS antenna options, and the reader connector pinouts.

## UART reader modules
PikaReader can use RFID reader modules that connect to a serial port (UART) of the Pi, instead of network readers or together with them. [Reference Parts List](Reference-Parts-List#uart-reader-modules-experimental) lists the modules.

**This is experimental.** Neither the wiring below nor PikaReader's support for these modules has been tried with a real module yet. Both come from the makers' documents.

| Signal | HAT connector pin | J8 | J7 |
|---|---|---|---|
| Pi RX, from the module's **TX** | 1 | GPIO 9 (pin 21) | GPIO 13 (pin 33) |
| Pi TX, to the module's **RX** | 2 | GPIO 8 (pin 24) | GPIO 12 (pin 32) |
| +5V | 3 | from the 5V converter | from the 5V converter |
| GND | 4 | GND | GND |
| EN (3.3V output) | 5 | GPIO 5 (pin 29) | GPIO 6 (pin 31) |

### The enable pin
**Get this right before you connect a module: the wrong wiring puts 5V on a Pi pin that only takes 3.3V.** Most modules leave EN (pin 5) empty:

| Module | EN (pin 5) | In the harness |
|---|---|---|
| ThingMagic M7e (all) | **Empty** | Leave the module's RUN pin (14) open. It is pulled up to 5V inside the module |
| Chafon CF-E714 | **Empty** | Leave the module's EN pin (14) open. It is pulled up to 5V inside the module |
| ThingMagic M6e, full size | **Empty** | Tie the module's SHUTDOWN pin (14) to GND |
| ThingMagic M6e Nano | **Empty** | Leave the module's ENABLE pin open |
| TSL 311x, 341x | **Empty** (simplest) | Tie the module's ENABLE pin (5) to its supply pins (1-4). Or wire it to EN instead, **never both** |
| Chafon MU914 | Wired | Module pin 14 to EN. Never tie it to 5V |

* The HAT's [`README.md`](https://github.com/PikaTimer/PikaReader4Pi/blob/main/assets/README.md#reader-harness-notes-j7--j8) has the full pinouts and the connector part numbers. They apply to hand wiring too.
* **Label every harness with its module.** The M6e, M7e, CF-E714 and MU914 share a 15-pin layout, so the harnesses look the same, but they aren't interchangeable.
* **Test a new harness before it goes near the Pi:** power the module through it from a separate 5V supply, and measure the wires that go to the Pi. The module's TX, and EN if it is wired, must read 3.3V or less.
* Some breakout boards shift the signals to 5V, such as SparkFun's M6e Nano board. Don't connect those to the Pi.
* **Never read on an antenna port with no antenna.** It can damage the module. Disable the ports you don't use in PikaReader (`setup.sh` asks which ones you use).

### Without the custom HAT (Options A and B)
Wire the module to the same GPIO pins, following the table above. The HAT has some protection that you have to add yourself:
* Put a **1 kΩ resistor in series** with each Pi RX wire, and with EN if you use it.
* Take the module's 5V and GND **from the 5V converter**, not from the GPIO header. Modules draw up to 2.5 A (see [Power Wiring](Power-Wiring#uart-reader-modules)). Connect the module's GND to the Pi's GND too.

You can also connect a module through a USB serial adapter. Its signals must be 3.3V, and the module still needs its power from the 5V converter.

The Pi's serial ports have to be turned on. `setup.sh` does that, or see [UART Reader Modules](Prepping-the-Raspberry-PI#uart-reader-modules).
