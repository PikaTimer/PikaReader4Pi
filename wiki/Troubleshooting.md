# Troubleshooting

## Where to look
* **PikaReader4Pi's log**: `/opt/pikareader/logs/PikaReader4Pi.log` if you used the installer, otherwise `~/PikaReader4Pi.log` (the `file` setting in `[Logging]`). It has the button presses, trigger timing, status changes (reading / idle, readers, antennas, reader profile, network, time sync), battery messages, I2C errors and PikaReader restarts.
  * Every start begins a new log. The previous 5 are kept as `PikaReader4Pi.log.1` (the newest) to `.5`. If PikaReader4Pi keeps failing at startup, systemd restarts it every 5 seconds, which soon replaces the older logs: copy any you need.
  * `reading -> idle (not from the button)` means something else stopped the readers, such as the web UI, PikaRelay or the timing software.
  * For more detail, set `level = "debug"` in `[Logging]` and restart PikaReader4Pi.
  * `journalctl -u pikareader4pi -f` shows the same messages live. Look there if the LCD shows "Config Error", because the log file's location isn't known until the config is read.
* **PikaReader's console output**: `/tmp/PikaReader.console.log` (the `console_log` setting). Each automatic restart adds a `==== PikaReader4Pi restarting PikaReader ... ====` banner with the reason, below the output of the run that failed. `/tmp` is cleared at boot, so copy the file before rebooting if you need it.
* **JVM crash reports**: `/opt/pikareader/logs/hs_err_*.log` (the `-XX:ErrorFile` setting in the launcher).
* **Kernel out-of-memory kills**: `sudo dmesg | grep -i -e oom -e killed`.

## The LCD is blank or shows garbage
* Check that the LCD shows up at address `27` in `i2cdetect -y 1`. If not, check the wiring and the I2C setup in [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI).
* Adjust the contrast potentiometer on the back of the LCD.
* PikaReader4Pi recovers from I2C errors by itself (they are logged as `LCD write failed`), and it repaints the screen every 10 seconds, so a glitch caused by a loose wire clears itself once the wire is fixed.

## The battery shows `BAT:ERR`
The INA237 can't be read. Check that it shows up at address `40` in `i2cdetect -y 1`, and check its wiring. PikaReader4Pi keeps retrying and logs `INA237 read failed`.

## The battery % looks wrong
* Check `chemistry`, `cells` and `capacity` in `[Battery]`, and look in the log for `is outside the ... range`.
* Right after charging, the % reads high for a while.
* Run the calibration in [Battery Setup and Calibration](Battery-Setup-and-Calibration).

## It stays on the time-sync screen
PikaReader4Pi waits until chrony reports a stratum above 0. Press the trigger button to skip the wait. To fix the cause:
* If row 3 shows `NTP:0`, chrony has no time source. Check that `local stratum 8` is in `/etc/chrony/chrony.conf`, so that the RTC-backed clock is used when there is no GPS or network. Check the RTC with `sudo hwclock -r`.
* If row 3 shows `NTP:?`, the `ntp_stratum` command failed. Run `chronyc tracking` by hand.
* If `GPS:?` is shown, `gpscsv` failed. Check that gpsd is running (`systemctl status gpsd`) and that `gpsd-clients` is installed. Without a GPS, set `gps_status = "echo 0"`.

## No GPS fix (the clock indicator never shows `G`)
* Check the GPS on its own with `cgps`. A first fix can take several minutes, and it needs a view of the sky (use the external antenna in the case).
* **USB-3 interference**: a device in a blue USB-3 port, including a USB network adapter, can drown out the GPS signal. Move it to a USB-2 port.
* **Custom HAT with the on-board GPS** (build option 1): it only works with an active antenna on J12. The green FIX LED is on while it has a 3D fix.
* Check the PPS with `sudo ppstest /dev/pps0` and the chrony sources with `chronyc sources`. The PPS source should be selected (`*`).

## The custom HAT's GPS sends nothing at all
This is for the on-board GPS (Quectel LC76G, build option 1) only. Run `gpspipe -r -n 20`. If it prints lines that start with `$G`, the GPS is working and doesn't need a reset, even if it has no fix (which is normal indoors). If there are none, the GPS may not have restarted cleanly after a very quick unplug and replug. Either unplug the unit for a few seconds, or reset the GPS:
```
sudo pinctrl set 7 op dl; sleep 0.2; sudo pinctrl set 7 ip pn
```

## The clock is exactly one second out
The NMEA `offset` in the chrony settings is too far from the real value, so chrony puts the GPS pulse on the wrong second. See [Measuring the NMEA offset](Prepping-the-Raspberry-PI#measuring-the-nmea-offset).

## The clock is wrong after the power has been off
With no GPS or network, the time comes from the RTC. A second or two of drift after a few days off is normal. If it is out by much more:
* Check the RTC with `sudo hwclock -r`, and check that its coin cell is fitted, + side up, and not flat.
* **Custom HAT with the on-board RTC** (build options 1 and 2): this RTC only keeps time without power once its battery backup has been turned on. Run `sudo hwclock --param-get bsm`. If it doesn't report `0x2`, follow [Custom HAT RTC](Prepping-the-Raspberry-PI#custom-hat-rtc-rv-3032).
* Leave the unit on for at least 15 minutes with a GPS fix or a network. chrony copies the time to the RTC about every 11 minutes.

## The buttons, LED or buzzer don't work
* **"GPIO Error"** on the LCD: a pin in `[GPIO]` is not a usable GPIO, or `pin_numbering` doesn't match the numbers you used. The reason is on the LCD and in the log.
* Check the wiring against [GPIO Wiring](GPIO-Wiring). Each button connects its pin to **ground** when pressed.
* The log shows `Reading Button Pushed!` and `Trigger Button Pressed!` for each press, which tells you whether the press reached the software.
* Make sure no other program (e.g. an old copy of PikaReader4Pi) is using the same pins.

## The buzzer is too quiet
* Set `button_vol` and `read_vol` to `100`. At 100 the buzzer is switched fully on. Below 100 it is driven with PWM, which makes an active buzzer quieter.
* Make sure it is an **active** buzzer rated for 3 V.
* For more volume, use a louder 5 V active buzzer switched by a small NPN transistor from the GPIO pin.

## PikaReader keeps restarting
* Read the restart reason in the log and in the banner in `/tmp/PikaReader.console.log`:
  * `exit code 3: OutOfMemoryError`: raise `-Xms` and `-Xmx` (keep them equal) in the launcher script, and `-Xmn` to a quarter of that.
  * `killed by SIGKILL (the kernel OOM killer?)`: the Pi ran out of memory, or the service reached its cap (`MemoryMax`, 80% of the Pi's RAM). Lower `-Xms` and `-Xmx`, or use a Pi with more memory.
  * `not answering HTTP`: PikaReader hung. Check its console log.
* If the log says `start_cmd returned straight away`, the launcher starts java in the background. Change it to `exec java ...` (see [Install / Configure PikaReader](Install-Configure-PikaReader)).
* To investigate without automatic restarts, set `auto_restart = false` in `[PikaReader]`.

## A UART reader doesn't connect
This is for [UART reader modules](GPIO-Wiring#uart-reader-modules) (experimental). The LCD stays on `R1 Connecting...`. PikaReader's console log has the reason.
* **The device isn't there** (`ls -l /dev/ttyAMA*` or `ls /dev/serial/by-id/`): check the `dtoverlay=` line in `/boot/firmware/config.txt`, and reboot after you change it. The names differ between a Pi 4 and a Pi 5: see [UART Reader Modules](Prepping-the-Raspberry-PI#uart-reader-modules).
* **Permission denied**: add the user that runs PikaReader to the `dialout` group, then reboot.
* **The Pi's pins are in the wrong mode**: `pinctrl get 8,9,12,13` must show `TXD` on GPIO 8 or 12 and `RXD` on GPIO 9 or 13, for the connector you use. If not, check that SPI is off (`sudo raspi-config nonint do_spi 1`) and that no other board uses the pins.
* **The module doesn't answer**:
  * TX and RX may be swapped: the module's TX goes to pin 1, and its RX to pin 2.
  * It may be switched off by its enable pin. Check the [enable pin table](GPIO-Wiring#the-enable-pin). A harness made for an M6e keeps an M7e or a CF-E714 off, and the other way round.
  * Measure 5 V at the module, not only at the converter.
* **Unknown reader type**: PikaReader is too old. These modules need v1.0_rc2 or newer. Run `setup.sh` and pick "update".

## A UART reader is connected but reads nothing
* **ThingMagic**: without a region the module doesn't transmit, and PikaReader's log says so. Set `"Module Region"` (see [Install / Configure PikaReader](Install-Configure-PikaReader#uart-reader-modules-experimental)).
* **TSL and Chafon**: check the region in the module with the maker's software.
* Check that the ports with antennas aren't set to `Disabled`.
* **Reading stops and starts**: the module may be too hot. PikaReader pauses for 30 seconds each time. Improve its cooling, or lower the power.

## An antenna port shows `?`
PikaReader doesn't know yet whether there is an antenna on that port. This is normal for a UART reader module just after it connects, and it changes to `C` once a tag is read on the port. Disable the ports you don't use: reading on an open port can damage the module.

An antenna can also show `X` while it works. The ThingMagic M6e looks for a DC path to ground, which some antennas don't have. PikaReader still reads on that port.

## "PikaReader Not Responding" when pressing the button
PikaReader isn't answering on its HTTP port. Check that it is running (`pgrep -a java`), that `port` in `[PikaReader]` matches PikaReader's port, and check its console log.

## The IP address shows "No Network"
The unit has no default route, i.e. no wired or wireless network with internet or a gateway. The reader network deliberately has no gateway, so it doesn't count. Check `nmcli device` and `ip route`.
