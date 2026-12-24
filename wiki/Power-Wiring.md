# Power Wiring

This page covers the unit's basic electrical wiring: the battery, power switch, battery monitor, converters, reader power, fan, and the Raspberry Pi's 5V supply. The Pi's connections to the buttons, LCD, buzzer and sensors are covered in [GPIO Wiring](GPIO-Wiring).

![PikaReader4Pi power wiring](images/power-wiring.svg)

## Wiring steps
1. Connect the battery + to the On/Off switch, and the switch to Vin+ of the INA237 voltage monitor.
2. Connect Vin- to the + input (VIN+) of the 9-36V to 5V converter and the DC+ input of the PoE+ injector.
3. Connect the battery negative terminal to the negative inputs of the 5v converter (VIN-) and the PoE+ injector (DC-).
4. Connect the 5v positive to GPIO pin #2 on the Raspberry Pi, the anode of the Power LED (part of the on/off switch), and the positive lead of the 5v Fan.
5. Connect the 5v negative (GND) to GPIO pin #6 on the Raspberry Pi, the cathode terminal of the Power LED, and the negative lead of the 5v Fan.
6. Connect the PoE+ injector's PoE port to the RFID reader, and its data port to the USB Ethernet adapter. The adapter goes in one of the Pi's USB-2 ports.
7. Connect the INA237's own power (3.3V) and I2C pins to the Pi, as described in [GPIO Wiring](GPIO-Wiring).

The diagram's source is `images/power-wiring.svg` in this wiki. It is plain SVG, so it can be edited in any text editor.

## Notes
* The INA237 must sit on the **positive** side, between the switch and everything the battery powers, so it measures the whole unit's current. PikaReader4Pi assumes the Adafruit board's 15 mΩ shunt, I2C address 0x40, and a pack voltage below the INA237's 85 V limit.
* Where the Pi's 5v goes in depends on how you make the GPIO connections (see [GPIO Wiring](GPIO-Wiring)):
  * **Directly or with the Pi-EzConnect HAT**: GPIO pin #2 (5v) and pin #6 (GND), as above.
  * **Adafruit Ultimate GPS hat**: you can instead connect the 5v supply to the 5v and GND rails along the edge of the GPS hat board.
  * **Custom PikaReader4Pi HAT**: connect the 5v supply to the HAT's **J9** screw terminal (5V on the left, GND on the right, 20-26 AWG wire). For more than about 3 A (15 W) on the 5v side, solder 18 AWG wires to the **J10** pads instead. The HAT has no fuse, so put one in the supply lead.
* Feeding 5v into the GPIO header bypasses the Pi's USB-C input protection, and there is no reverse-polarity protection. Use a good quality regulated converter, check the polarity before you power up, and **don't plug in USB-C power at the same time**.

## Fan
The fan's power always comes straight from the 5v converter, as above. PikaReader4Pi does not control the fan.
* **Always-on fan (2 or 3 wires)**: connect + and - to the 5v supply. The fan runs whenever the unit is on.
* **PWM fan (4 wires)**: connect + and - to the 5v supply. Connect the fan's PWM (control) wire to the Pi's pin 12 (GPIO 18), as described in [GPIO Wiring](GPIO-Wiring). The Pi then sets the fan speed by temperature through a device tree overlay (see the cooling section of [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI)). Leave the fan's tachometer wire unconnected.
