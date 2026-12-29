# To do: test the UART readers

PikaReader (v1.0_rc2 and newer) can read from TSL, ThingMagic and Chafon modules on the HAT's J7 and J8 connectors, or on a USB serial adapter. `setup.sh`, the wiki, the HAT README and the LCD support them, but **nothing here has been tried with a real module, Pi or HAT.** Everything comes from the makers' documents, the Raspberry Pi kernel's device trees and simulated runs. Keep calling the types "experimental" until this list is done.

Background: "UART (Serial) Reader Modules" in PikaReader's [Gory Details](https://github.com/PikaTimer/PikaReader/blob/master/Gory%20Details.md#uart-serial-reader-modules), and "Reader harness notes" in `assets/README.md`.

## Test on hardware

**Harnesses (first: a wrong one can damage a Pi)**
- [ ] Each harness: the voltage on the module's TX and enable pins, before it goes near a Pi. TX must be 3.3 V or less
- [ ] M7e and CF-E714: the enable pin really is pulled up to 5 V, and the module runs with it open
- [ ] 5 V at the module, and the module's temperature, at full power
- [ ] The 5 V converter's ripple under load (the M7e needs less than 25 mV)

**Connectors**
- [ ] J8 and J7 on a Pi 4 (`ttyAMA4`, `ttyAMA5`) at 921600 baud
- [ ] J8 and J7 on a Pi 5 (`ttyAMA3`, `ttyAMA4`): the names come from the device tree
- [ ] The `gpio=5=op,dh` and `gpio=6=op,dh` lines switch a TSL and an MU914 on at boot

**setup.sh** (so far only run on a Mac, with the system commands faked)
- [ ] A unit with UART readers only: no reader network, one reboot, and the reader connects
- [ ] Network readers only, and one of each
- [ ] Update, then reconfigure, on a unit installed with v1.0.2 or older
- [ ] Changing from a network reader to a UART reader deletes the `readers` connection

**PikaReader4Pi**
- [ ] Unplugging a USB serial adapter doesn't stop PikaReader (`process_group=0` in `start_pikareader`)
- [ ] The LCD's port letters and meters with a one- or two-port module

## Look up
- The M7e Pico and Deka guides haven't been read. The docs treat them like the other M7e modules: leave the enable pin open.
- The CF-E714's connector. If it is the same Molex family as the M7e's, its two power contacts are rated for 1 A each, but the module can draw 2.5 A.
- The JST XH contact rating (about 3 A, from memory).
- Whether an M6e Nano in North America needs the region `NA2` (`setup.sh` suggests it).

## Sources
- [M7e Hecto User Guide](https://cdn.sparkfun.com/assets/8/5/2/4/d/M7E_HECTO_User_Guide.pdf)
- [M6e manual, connector page](https://www.manualsdir.com/manuals/640735/thingmagic-m6e.html?page=25)
