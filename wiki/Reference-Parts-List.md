# Reference Parts List

Below is the reference list of parts required to build a standalone PikaReader. Prices are accurate as of May 2026 and subject to change without notice.

### Case:
* Packout Case | $37 | https://www.homedepot.com/p/Milwaukee-PACKOUT-5-Compartments-Small-Parts-Organizer-48-22-8435/303005752

### Power:
* Battery (160Wh) | $60 | https://www.amazon.com/dp/B0FX8KFSSG
* Voltmeter (INA237) | $10 | https://www.adafruit.com/product/6340
* Cable for INA237 | $2 | https://www.adafruit.com/product/5385
* POE+ Injector | $22 | https://www.amazon.com/dp/B0CRVQ4GZ1/
* 2.1 / 5mm connector | $2 | https://www.adafruit.com/product/369
* 5v Step Down transformer: EA50-5V | $7 | https://www.amazon.com/dp/B09VY3WQ93

PikaReader4Pi's default battery settings (`chemistry = "LiPo"`, `cells = 7`, `capacity = 160`) are for this reference 160 Wh, 24 V pack. If you use a different battery, change those settings to match it. See [Battery Setup and Calibration](Battery-Setup-and-Calibration). The INA237 can measure packs up to 85 V.

### Raspberry Pi (4b w/ 1G):
* Raspberry PI 4b (1g) | $35 | https://www.pishop.us/product/raspberry-pi-4-model-b-1gb/
* SD Card | $27 | https://www.bhphotovideo.com/c/product/1987067-REG/sandisk_sdsqqnr_064g_gn6ia_64gb_high_endurance_microsdhc.html
* Passive Cooling Case | $12 | https://www.amazon.com/dp/B07VD568FB
* Pi Case | $7 | https://www.amazon.com/gp/product/B074T7D1V5/

A Raspberry Pi 5 also works. PikaReader4Pi finds the Pi 5's GPIO chip automatically.

### RTC and GPS Module for TimeSync:
* GPS Hat | $30 | https://www.adafruit.com/product/2324
* GPIO Stacking Header | $3 | https://www.adafruit.com/product/2223
* 28db GPS Antenna (optional with the GPS Hat, required with the custom HAT's on-board GPS, build option 1)| $8 | https://www.amazon.com/dp/B0C3H6BKHC
* DS3231 Based TCXO RTC | $15 | https://www.adafruit.com/product/4282
* CR1220 coin cells for the GPS hat and the RTC (one each)

### 2nd NIC for dedicated link to the RFID Reader (network readers only):
* USB Ethernet | $12 | https://www.amazon.com/dp/B00MYTSN18

NOTICE: USB3 based adapters will jam the GPS signal. Ensure the adapter works with USB-2 ports and connect the adapter to the USB-2 ports on the Raspberry PI (not the blue ones)

### Buttons, Switches and Buzzer:
* On/Off Switch | $5 | https://www.adafruit.com/product/916
* LED Momentary Switch (start/stop reading, with the "reading" LED) | $5 | https://www.adafruit.com/product/560 (the LED's built-in resistor value isn't published: check it before wiring, see [GPIO Wiring](GPIO-Wiring))
* Yellow Momentary Switch (trigger) | $1 | https://www.adafruit.com/product/1502
* Active Piezo Buzzer, 3-5V | $1-2 | any generic "active" buzzer (it has a built-in oscillator and beeps when given DC power; a "passive" buzzer will not work)

The buzzer is driven straight from a GPIO pin, so it is only as loud as 3.3 V and a few mA allow. For a noisy finish line, pick the loudest 3 V-rated active buzzer you can find.

### 20x4 LCD:
* 20x4 LCD | $10 | https://www.amazon.com/SunFounder-Interface-Backlight-Compatible-Raspberry/dp/B0CLGVYPYW?th=1
* Jumper | $2 | https://www.adafruit.com/product/3950

### Cooling:
* 60mm Fan (5V) | $17 | https://www.amazon.com/gp/product/B01K4HVBBU/
* Fan Filter (x2) | $6 | https://www.coolerguys.com/collections/60mm-grills-filters/products/60mm-aluminum-fan-filter-black
* Fan Guard | $1 | https://www.coolerguys.com/products/60mm-black-finger-grill-fan-guard

The fan runs from the 5 V converter. You can either run it all the time, or use a 4-wire PWM fan and let the Pi set its speed by temperature through GPIO18. See [Power Wiring](Power-Wiring), [GPIO Wiring](GPIO-Wiring) and the cooling section of [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI).

### Network Cables:
* RJ-45 Panel Mount | $5 | https://www.amazon.com/dp/B09WM63PGR
* 6in Patch Cables (3) | $5 | https://www.amazon.com/dp/B0FR8WP2J5

### Miscellaneous:
* 22 gauge wire | $11 | https://www.amazon.com/gp/product/B09X45S4L1/
* rp-tnc -> bnc adapter | $10 | https://www.americanradiosupply.com/rp-tnc-male-to-bnc-female-coaxial-adapter-connector-rfa-8933/

### Connecting the GPIO parts (pick one):
There are three ways to connect the buttons, LCD, buzzer and sensors to the Pi. See [GPIO Wiring](GPIO-Wiring) for how each one works.

**A: Pi-EzConnect HAT** (screw terminals, no soldering):
* Pi-EzConnect HAT | $20 | https://www.adafruit.com/product/2711
* GPIO Stacking Header | $3 | https://www.adafruit.com/product/2223

**B: JST-XH connectors soldered onto the GPS HAT's prototype area:**
* Right-angle JST-XH headers (2, 3 and 4 pin), with matching housings and crimp contacts (an assortment kit) | ~$10
* JST-XH crimp tool

**C: Custom PikaReader4Pi HAT** (the design files are in the [`assets` directory](https://github.com/PikaTimer/PikaReader4Pi/tree/main/assets) of the repository):
* PCB from OSH Park or another fab | ~$6-10 per board
* Parts from your build option's BOM in the HAT's assembly package. The BOM includes the HAT's own GPIO stacking header. The prices are per board, when you build 20:

| Build option | Parts | Also needed |
|---|---|---|
| **1. Full build** (connectors, GPS and RTC) | ~$20 | The 28db GPS antenna listed above, a 50 Ω u.FL to SMA adapter cable, and a CR1225 coin cell (a CR1220 also fits) |
| **2. Connectors and RTC** | ~$11 | The GPS HAT listed above with its CR1220, and a CR1225 coin cell (a CR1220 also fits) |
| **3. Connectors only** | ~$8 | The GPS HAT, a GPIO stacking header for it, the PiRTC listed above, and a CR1220 for each |

Options 2 and 3 have cheaper boards, but the GPS HAT (~$30) and the PiRTC (~$15) make them cost more overall than the full build. They make sense if you already have those boards, or want fewer small parts to solder. See [GPIO Wiring](GPIO-Wiring#option-c-custom-pikareader4pi-hat) to choose.

For every build option you also need:
* JST-XH housings, crimp contacts and a crimp tool for the harnesses
* For the 5V power lead to J9 (JST-VH, see [Power Wiring](Power-Wiring#custom-hat-power-plug-j9)):
  * a JST VHR-2N housing and two JST SVH-41T-P1.1 contacts
  * 16 AWG wire (the 22 gauge wire listed above is too thin for this)
  * an inline fuse holder with a fuse of 10 A or less
  * a crimp tool that takes JST-VH contacts on 16 AWG wire. Many JST-XH tools don't. You can also buy a ready-made lead with a VHR-2N plug: make sure it is 16 AWG, and check its polarity


## Base Cost: About $350

### Supported RFID Readers:
* Impinj R420 | $variable | https://www.atlasrfidstore.com/impinj-speedway-revolution-r420-uhf-rfid-reader-4-port/

Zebra FX7400, FX7500, FX9500, FX9600 and FXR90 readers also work.

The LCD shows the status of up to two 4-port readers.

### UART reader modules (experimental):
PikaReader v1.0_rc2 and newer can use these modules on one of the Pi's serial ports, instead of a network reader. **None of them has been tested with a real module yet**, so only buy one if you want to help test.

| Maker | Modules | Antenna connector |
|---|---|---|
| TSL | 3113, 3115, 3117, 3119, 3417, 3419 | MMCX (3117, 3417 and 3419) |
| ThingMagic | M6e, M6e Micro, M6e Nano, M7e Pico, Deka, Hecto, Mega, Tera | Depends on the module and its carrier board: U.FL or the board's edge on an M7e |
| Chafon | CF-E710, CF-E714, CF-E718, and maybe the MU914 | SMA (CF-E714) |

You also need:
* A pigtail from each of the module's antenna connectors to your antenna cable's connector
* A harness from the module to J7 or J8, or to the same pins:
  * a JST XHP-5 housing and contacts for the Pi's end
  * for the ThingMagic M7e carrier boards: a Molex 51021-1500 housing with 63811-0300 contacts. The M6e, CF-E714 and MU914 use the same 15-pin layout, but check the connector before you order
  * for the TSL modules: an 18-pin, 0.5 mm flex cable (Molex 0151660183 or 0152660183) and a breakout board for it
* Without the custom HAT: 1 kΩ resistors for the signal wires
* A 5 V converter that can supply the Pi and the modules, and a metal plate to cool them (see [Power Wiring](Power-Wiring#uart-reader-modules))

A unit with only these modules doesn't need the PoE+ injector or the USB network adapter. See [GPIO Wiring](GPIO-Wiring#uart-reader-modules) for the wiring. **Read its enable pin table first.**

## Total Costs:
* w/ R420 (Used: $750 ea): $1,100
* w/ 2xR420 (Used: $750 ea): $1,850
