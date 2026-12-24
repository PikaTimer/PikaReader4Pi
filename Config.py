#
# Copyright (C) 2026 John Garner <segfaultcoredump@gmail.com>
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
"""PikaReader4Pi's config file: its location, its defaults, and loading it.

Kept apart from PikaReader4Pi.py (which opens the LCD as soon as it is imported) and
free of hardware imports, so setup.sh can build a config file from these defaults.
"""

import logging
import os
from pathlib import Path

import tomlkit

log = logging.getLogger(__name__)

# The config file. setup.sh installs put it in /opt/pikareader/config and point
# PIKAREADER4PI_CONFIG at it from the systemd unit.
CONFIG_FILE = Path(os.environ.get("PIKAREADER4PI_CONFIG") or "~/.PikaReader4Pi.cfg").expanduser()


def create_default_config():
    doc = tomlkit.document()

    # Global comments
    doc.add(tomlkit.comment("PikaReader4Pi Settings"))

    # GPIO
    gpio = tomlkit.table()
    gpio.add(tomlkit.comment("GPIO Settings"))
    gpio.add(tomlkit.comment("Pins are physical header pin numbers, or BCM GPIO numbers if pin_numbering = \"bcm\"."))
    # (Settings added after the first release carry an inline comment, so it is copied into existing config files too)
    gpio.add("pin_numbering", tomlkit.item("board").comment("\"board\" = physical header pins, \"bcm\" = GPIO/BCM numbers"))
    gpio.add("start_button", 40)
    gpio.add("trigger_button", 38)
    gpio.add("reading_led", 36)
    gpio.add("buzzer_pwm", 35)
    doc.add("GPIO", gpio)

    # PikaReader
    pikareader = tomlkit.table()
    pikareader.add(tomlkit.comment("PikaReader Settings"))
    pikareader.add("start_cmd", "/opt/pikareader/bin/PikaReader.sh")
    pikareader.add("port", 8080)
    pikareader.add("stop_cmd", tomlkit.item("pkill java").comment("Command run on exit to stop PikaReader"))
    pikareader.add("console_log", tomlkit.item("/tmp/PikaReader.console.log").comment("PikaReader's console output"))
    pikareader.add("auto_restart", tomlkit.item(True).comment("Restart PikaReader if it exits or stops responding"))
    pikareader.add("health_timeout", tomlkit.item(60).comment("Seconds without an HTTP answer before a hung PikaReader is restarted (0 = never)"))
    doc.add("PikaReader", pikareader)

    # Battery
    battery = tomlkit.table()
    battery.add(tomlkit.comment("Battery Settings"))
    battery.add(tomlkit.comment("Capacity in Wh (Ah x nominal pack voltage)"))
    battery.add("capacity", 160)
    battery.add("chemistry", tomlkit.item("LiPo").comment("\"LiPo\", \"Li-ion\" (NMC 18650/21700 packs), \"LiFePO4\" or \"custom\""))
    battery.add("cells", tomlkit.item(7).comment("Cells in series, e.g. 7 for a 24V LiPo, 4 for a 12V LiFePO4. 0 = use nominal_voltage"))
    battery.add("nominal_voltage", tomlkit.item(0).comment("Pack voltage on the label (12, 12.8, 18, 24...), only used when cells = 0"))
    battery.add("internal_resistance", tomlkit.item(0).comment("Pack resistance in milliohms, for voltage sag correction. 0 = measure it"))
    battery.add("custom_curve", tomlkit.item([]).comment("Per-cell [volts, percent] points from 0 to 100% for chemistry = \"custom\""))
    battery.add("log_file", tomlkit.item("").comment("CSV of readings once a minute, for building a custom_curve (\"\" = off). Not in /tmp"))
    battery.add(tomlkit.comment("Status file for main app to ingest battery level info"));
    battery.add("status_file", "/tmp/pikareader.status")
    doc.add("Battery", battery)

    # System Commands
    system = tomlkit.table()
    system.add(tomlkit.comment("OS Status Commands"))
    system.add("ntp_stratum", "chronyc  tracking | grep Stratum | awk \'{print $3}\'")
    system.add(tomlkit.comment("Set gps_status to \"echo 0\" if you don't have a gps"))
    system.add("gps_status", "gpscsv -f mode -n 1 --header 0")
    doc.add("System", system)

    # Buzzer Volume
    buzzer = tomlkit.table()
    buzzer.add(tomlkit.comment("Buzzer Settings"))
    buzzer.add(tomlkit.comment("0 - 100. At 100 the buzzer is driven directly (loudest) instead of by PWM."))
    buzzer.add("button_vol", 100)
    buzzer.add("read_vol", 100)
    doc.add("Buzzer", buzzer)

    # Logging
    logs = tomlkit.table()
    logs.add(tomlkit.comment("Logging Settings"))
    logs.add("file", tomlkit.item("~/PikaReader4Pi.log").comment("This run's log; the previous ones are .1 (newest), .2, ... (\"\" = no file)"))
    logs.add("level", tomlkit.item("info").comment("\"debug\", \"info\", \"warning\" or \"error\""))
    logs.add("keep", tomlkit.item(5).comment("Previous logs to keep. A new log is started on every start"))
    doc.add("Logging", logs)

    return doc

def load_config(target):
    # Create a reference map of defaults
    defaults = create_default_config()
    is_updated = False

    # Setup default if it doesn't exist
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w") as f:
            f.write(defaults.as_string())

    # Load and read the TOML file
    with open(CONFIG_FILE, "r") as f:
        config = tomlkit.parse(f.read())

        # Check root keys
        for key in defaults:
            if key not in config:
                config.add(key, defaults[key])
                is_updated = True
            # Check sub-tables (like server and database)
            elif isinstance(defaults[key], tomlkit.items.Table):
                for sub_key in defaults[key]:
                    if sub_key not in config[key]:
                        # Append the missing key and its default value into the sub-table
                        config[key].add(sub_key, defaults[key][sub_key])
                        is_updated = True

        # Scenario 3: If missing items were injected, save the file back without ruining comments
        if is_updated:
            log.info("Updating %s with missing values", CONFIG_FILE)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(config.as_string())

    # Update the caller's dictionary in place
    target.update(config)
