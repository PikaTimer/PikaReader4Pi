# Power Wiring

This page covers the unit's basic electrical wiring: the battery, power switch, battery monitor, converters, reader power, fan, and the Raspberry Pi's 5V supply. The Pi's connections to the buttons, LCD, buzzer and sensors are covered in [GPIO Wiring](GPIO-Wiring).

![PikaReader4Pi power wiring](images/power-wiring.svg)

## Wiring steps
1. Connect the battery + to the On/Off switch, and the switch to Vin+ of the INA237 voltage monitor.
2. Connect Vin- to the + input (VIN+) of the 9-36V to 5V converter and the DC+ input of the PoE+ injector.
3. Connect the battery negative terminal to the negative inputs of the 5v converter (VIN-) and the PoE+ injector (DC-).
4. Connect the 5v positive to GPIO pin #2 on the Raspberry Pi, the anode of the Power LED (part of the on/off switch), and the positive lead of the 5v Fan.
5. Connect the 5v negative (GND) to GPIO pin #6 on the Raspberry Pi, the cathode terminal of the Power LED, and the negative lead of the 5v Fan.
6. For a network reader, connect the PoE+ injector's PoE port to the RFID reader, and its data port to the USB Ethernet adapter. The adapter goes in one of the Pi's USB-2 ports. A unit that only has [UART reader modules](#uart-reader-modules) needs neither the injector nor the adapter.
7. Connect the INA237's own power (3.3V) and I2C pins to the Pi, as described in [GPIO Wiring](GPIO-Wiring).

The diagram's source is `images/power-wiring.svg` in this wiki. It is plain SVG, so it can be edited in any text editor.

## Notes
* The INA237 must sit on the **positive** side, between the switch and everything the battery powers, so it measures the whole unit's current. PikaReader4Pi assumes the Adafruit board's 15 mΩ shunt, I2C address 0x40, and a pack voltage below the INA237's 85 V limit.
* Where the Pi's 5v goes in depends on how you make the GPIO connections (see [GPIO Wiring](GPIO-Wiring)):
  * **Directly or with the Pi-EzConnect HAT**: GPIO pin #2 (5v) and pin #6 (GND), as above.
  * **Adafruit Ultimate GPS hat**: you can instead connect the 5v supply to the 5v and GND rails along the edge of the GPS hat board.
  * **Custom PikaReader4Pi HAT**: connect the 5v supply to the HAT's **J9** plug. See [Custom HAT power plug (J9)](#custom-hat-power-plug-j9).
* Feeding 5v into the GPIO header bypasses the Pi's USB-C input protection, and there is no reverse-polarity protection (the custom HAT adds its own). Use a good quality regulated converter, check the polarity before you power up, and **don't plug in USB-C power at the same time**.

## Custom HAT power plug (J9)
J9 on the [custom PikaReader4Pi HAT](GPIO-Wiring#option-c-custom-pikareader4pi-hat) is a 2-pin JST-VH connector on the left edge of the board, rated for 10 A. It is bigger than the JST-XH connectors used for everything else, and needs its own plug and contacts:

| Part | Number |
|---|---|
| Plug housing | JST VHR-2N |
| Contacts (2) | JST SVH-41T-P1.1 (for 20-16 AWG wire) |
| Wire | 16 AWG with insulation 1.7-3.0 mm across, as short as practical |

* **Polarity**: with the board seen from above and its GPIO header at the top, the **upper pin is +5V** and the lower pin is GND. Check it with a meter before you plug it in for the first time.
* **Fuse**: the HAT has no fuse, so put one of 10 A or less in the +5v lead.
* **Voltage**: use a 5.1-5.2V supply if you can, because a little is lost in the plug and the wires. **Never connect 12V**: a 12V lead with the same plug fits, and will damage the HAT and the Pi. Label the lead.
* **Load**: the Pi needs up to 3 A. [UART reader modules](#uart-reader-modules) on J7 or J8 add up to 2.5 A each. A reader on PoE doesn't use this supply.

## UART reader modules
[UART reader modules](GPIO-Wiring#uart-reader-modules) (experimental) run from the 5v converter, not from the PoE+ injector: through J7 or J8 on the custom HAT, or with their own wires from the converter. Never power one from the Pi's GPIO header or from a USB serial adapter.

| Module | Power at 5 V |
|---|---|
| TSL 311x, 341x | up to 2.0 A |
| Chafon CF-E714 | 1.5 A typical, 2.5 A maximum |
| ThingMagic M6e | about 1.5 A |
| ThingMagic M7e Hecto / Mega / Tera | about 3.1 / 5.8 / 7.2 W; up to 11 W for a Tera with a badly matched antenna |

* **Converter size**: allow 3 A for the Pi plus the maximum for each module. That is at least 35 W for two TSL modules, or 40 W for two CF-E714.
* **M7e modules need a clean supply**: 5 V ±5 %, with less than 25 mV of ripple. ThingMagic says this is needed to avoid damaging the module. Check the converter's datasheet.
* **Battery**: these modules raise the load on the 5v converter, which the INA237 measures like everything else.
* **Heat**: fix the module's heat sink face to a metal plate, and check its temperature at full power before a race.

## Fan
The fan's power comes straight from the 5v converter, as above, or from J5 if you use the custom HAT. PikaReader4Pi does not control the fan.
* **Always-on fan (2 or 3 wires)**: connect + and - to the 5v supply. The fan runs whenever the unit is on.
* **PWM fan (4 wires)**: connect + and - to the 5v supply. Connect the fan's PWM (control) wire to the Pi's pin 12 (GPIO 18), as described in [GPIO Wiring](GPIO-Wiring). On the custom HAT, all three wires go to J5. The Pi then sets the fan speed by temperature through a device tree overlay (see the cooling section of [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI)). Leave the fan's tachometer wire unconnected.
