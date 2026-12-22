# PikaReader4Pi: Raspberry PI UI for PikaReader

PikaReader4Pi is a python based script that links the RasberryPi buttons and LCD with 
a local [PikaReader](https://github.com/PikaTimer/PikaReader) instance

## Current Feature Highlights:
* Momentary button to Start / Stop Reading 
* 20x4 LCD output for system and antenna power meter display
* LED showing reading status
* Display Support for up to two connected 4-port readers
* Reader profile display and selection
* Trigger button support
* Active piezo buzzer for audible feedback

## Installation: 
On a stock Raspberry Pi OS Trixie (or newer) Pi, the guided installer does everything below:
```
curl -fsSL https://raw.githubusercontent.com/PikaTimer/PikaReader4Pi/main/setup.sh | sudo bash
```
It asks the setup questions, shows a summary, and only changes things once you confirm.
It installs everything under `/opt/pikareader` and runs it as the `pikareader` user.
If a reboot is needed part way through, it tells you how to continue.
Run it again (`sudo bash /opt/pikareader/bin/setup.sh`) to update or reconfigure.

To set it up by hand instead:
* Setup Raspberry Pi (Raspberry Pi OS Trixie or newer)
* Install/Configure [PikaReader](https://github.com/PikaTimer/PikaReader) 1.0 or newer
* Install PikaReader4Pi
* Run the PikaReader4Pi.py script and then review the config file at ~/.PikaReader4Pi.cfg to update the GPIO and OS commands as needed
  (GPIO pins are physical header pin numbers unless you set `pin_numbering = "bcm"`)
* Setup systemd to auto-start PikaReader4Pi upon boot

### PikaReader launcher (`start_cmd`, default `/opt/pikareader/bin/PikaReader.sh`)
PikaReader4Pi restarts PikaReader if it exits or stops answering HTTP for `health_timeout` seconds
(set `auto_restart = false` to turn this off). For that to work, the launcher must:
* run java in the foreground with `exec`, **not** in the background with `&`, so PikaReader4Pi can see the JVM exit
* pass `-XX:+ExitOnOutOfMemoryError`, so an OutOfMemoryError ends the JVM (exit code 3) instead of leaving it half-working
* set the heap size with `-Xmx`

For example:
```sh
#!/bin/sh
cd /opt/pikareader
exec java -Xmx512m -XX:+ExitOnOutOfMemoryError -XX:ErrorFile=/tmp/PikaReader_hs_err_%p.log -jar lib/PikaReader.jar "$@"
```
After a restart, PikaReader's console output is appended to `console_log` below a banner, so the crash's output is kept.

The design files for an optional custom HAT (connectors, GPS and RTC on one board) are in [`assets`](assets/README.md).
The [GPIO Wiring](https://github.com/PikaTimer/PikaReader4Pi/wiki/GPIO-Wiring) wiki page compares it with the other ways to wire a unit.

See the wiki pages at https://github.com/PikaTimer/PikaReader4Pi/wiki for more details.

## Usage:
* Press reading button to start reader (start happens when you let go)
* While stopped, press and hold the reading button for ¾ second to switch to the next reader profile (it beeps when you can let go)
* Press and hold the reading button for 2 seconds to stop the reader (it beeps when you can let go)
* Press the trigger button to create a 'trigger' in the chip feed

## Future Features:
* Wiki with build instructions 

# Required Python Libraries:
* socket
* asyncio
* time
* websockets 
* json
* datetime 
* os
* lgpio (python3-lgpio)
* smbus2
* threading 
* requests
* tomlkit
* pathlib

