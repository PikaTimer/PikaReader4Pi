#!/usr/bin/env python3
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

########
# After the 1st run, check the ~/.PikaReader4Pi.cfg file for the following:
#  - GPIO Assignments
#  - Command to start PikaReader
#  - Chronyc and gpscsv commands to snag ntp and gps status
#  - Battery capacity, chemistry and cells in series
#
#  NOTE: Battery % and runtime remaining come from BatteryGauge.py. Set the
#  [Battery] chemistry and cells for your pack; for the best accuracy, log one
#  full run-down and build a custom_curve with tools/battery_curve_from_log.py.

# Todo:
# Implement the python logging facility: write to /tmp, keep past 10 runs.
# Send GPS -> external status every minute if ntp shows we have a lock
# Create update script that syncs from github latest

import socket
import asyncio
import math
import signal
import subprocess
import sys
import textwrap
import traceback
import smbus2
from BatteryGauge import BatteryCurve, BatteryGauge, append_log, load_state, save_state
from Display import Display
from Gpio import Gpio
import time
import websockets
import json
from datetime import datetime
import os
import threading
import requests
import tomlkit
from pathlib import Path
from urllib.parse import quote

CONFIG = {}
CONFIG_FILE =  Path("~/.PikaReader4Pi.cfg").expanduser()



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
    pikareader.add("start_cmd", "/opt/PikaReader/bin/PikaReader.sh")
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

    return doc

def load_config():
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
            print("Updating config file with missing values...", flush=True)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(config.as_string())

    # Update our top-level dictionary in place
    CONFIG.update(config)

####
# Global Variables
reading_status = False
time_synced = 0
gps_lock = ''
last_chip_read = ''
read_count = 0
reader_profile = None  # {"id": ..., "name": ...} of PikaReader's current reader profile, from its STATUS messages
battery_gauge = None   # BatteryGauge, built from the [Battery] config in __main__

buzzer_lock = threading.Lock()

# GPIO parts, set up in init_gpio()
gpio = None
reading_led = None
buzzer = None
start_button = None
trigger_button = None

# Button handling
START_MIN_SECS = 0.05       # ignore bumps shorter than this
PROFILE_HOLD_SECS = 0.75    # while stopped: a shorter press starts the readers, a longer one picks the next profile
STOP_HOLD_SECS = 2.0        # hold the reading button this long to stop the readers
BEEP_MIN_INTERVAL = 0.12    # at most one read beep per this many seconds
HTTP_TIMEOUT = 3            # seconds to wait for PikaReader to answer
PROFILE_TIMEOUT = 35        # PUT /profile waits while every reader re-applies its settings (PikaReader allows 30 s)

# PikaReader process supervision (pikareader_supervisor)
pikareader_proc = None              # Popen of start_cmd; replaced on every restart
pikareader_lock = threading.Lock()  # held while (re)starting, so shutdown can't race a restart
shutting_down = threading.Event()   # set on exit: PikaReader is being stopped on purpose
RESTART_DELAYS = (5, 10, 20, 40, 60)  # seconds before each restart in a row; the last one repeats
STABLE_RUN_SECS = 300       # a run this long resets the restart backoff
QUICK_EXIT_SECS = 5         # start_cmd exiting 0 sooner than this means java was put in the background
HEALTH_GRACE_SECS = 90      # time for PikaReader to start up before its HTTP server is probed
HEALTH_INTERVAL_SECS = 10   # how often to probe GET /status
HEALTH_PROBE_TIMEOUT = 5    # seconds one probe may take

# --- INA237 CONFIGURATION ---
I2C_BUS = 1
DEVICE_ADDR = 0x40  # Replace with your specific INA237 I2C address
R_SHUNT = 0.015  # 0.015 Ohms (15 mOhms)

# --- INA237 REGISTER MAP ---
REG_CONFIG = 0x00
REG_ADC_CONFIG = 0x01
REG_VSHUNT = 0x04
REG_VBUS = 0x05

BATTERY_POLL_SECS = 2   # the INA237 averages over ~2.11 s (see init_ina237), so each poll covers the whole interval
BATTERY_STATE_FILE = Path("~/.PikaReader4Pi.battery.json").expanduser()  # keeps the estimate over a restart
BATTERY_SAVE_SECS = 300
BATTERY_LOG_SECS = 60

###
# The old school read power meter display (as seen in movies from the 80's)
# The LCD can store up to 8 custom symbols.
# There are 8 lines and we will use a space for 0 resulting in a total of 9 levels.
METER_GLYPHS = [
    bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F]),
    bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F, 0x1F]),
    bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x1F, 0x1F, 0x1F]),
    bytes([0x00, 0x00, 0x00, 0x00, 0x1F, 0x1F, 0x1F, 0x1F]),
    bytes([0x00, 0x00, 0x00, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F]),
    bytes([0x00, 0x00, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F]),
    bytes([0x00, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F]),
    bytes([0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F]),
]

# The only thing that talks to the LCD. Everything else just queues text with lcd_write().
display = Display(addr=0x27, backlight=1, glyphs=METER_GLYPHS)

# NTP stratum -> sync indicator next to the clock. Anything else is a remote NTP server.
SYNC_CHARS = {1: "G", 0: "X", 8: "L"}  # GPS, no real sync, local clock

# Row 0 holds the unit ID (left) and the IP address (right)
header_lock = threading.Lock()
header = {"unit_id": "", "ip": ""}


def read_word_ina237(bus, addr, reg):
    """Reads a 16-bit register from INA237 and fixes MSB/LSB ordering."""
    raw = bus.read_word_data(addr, reg)
    swapped = ((raw & 0xFF) << 8) | ((raw >> 8) & 0xFF)
    return swapped


def twos_complement(val, bits=16):
    """Converts raw unsigned binary to signed integer."""
    if (val & (1 << (bits - 1))) != 0:
        val = val - (1 << bits)
    return val


def init_ina237(bus, addr):
    """Initializes the INA237 with default continuous measurements."""
    bus.write_word_data(addr, REG_CONFIG, 0x0000)
    time.sleep(0.01)

    # ADC_CONFIG (reset value 0xFB68):
    #   Bits 15-12 MODE   = 0xB  continuous shunt and bus voltage (no temperature)
    #   Bits 11-9  VBUSCT = 0b111 4.120 ms
    #   Bits 8-6   VSHCT  = 0b111 4.120 ms
    #   Bits 5-3   VTCT   = 0b101 1.052 ms (not measured in this mode)
    #   Bits 2-0   AVG    = 0b101 256 samples
    # One averaged result takes 2 x 4.12 ms x 256 = 2.11 s, just longer than BATTERY_POLL_SECS,
    # so every poll gets an average over the whole time since the last one (which the energy count
    # in BatteryGauge needs). Long conversions also integrate out the switching converters' ripple
    # and short reader bursts. (4.12 ms once seemed to misbehave, but that was the old byte-order
    # bug writing a wrong value here, not the conversion time.)
    adc_config_val = 0xBFED

    # deal with the big-endian vs little-endian issue
    swapped_value = ((adc_config_val & 0xFF) << 8) | ((adc_config_val >> 8) & 0xFF)
    bus.write_word_data(addr, REG_ADC_CONFIG, swapped_value)
    time.sleep(0.01)


def read_ina237(bus):
    """Returns (bus voltage, shunt voltage) in volts."""
    raw_vbus = read_word_ina237(bus, DEVICE_ADDR, REG_VBUS)
    bus_voltage = twos_complement(raw_vbus, 16) * 0.003125  # 3.125 mV per LSB

    raw_vshunt = read_word_ina237(bus, DEVICE_ADDR, REG_VSHUNT)
    shunt_voltage = twos_complement(raw_vshunt, 16) * 0.000005  # 5 uV per LSB
    return bus_voltage, shunt_voltage


class GpioSetupError(Exception):
    pass


def init_gpio():
    ###
    # GPIO setup: the LED and buzzer are outputs, the buttons are pulled up (pressed = low).
    # Raises GpioSetupError with a short reason that fits on the LCD.
    global gpio, reading_led, buzzer, start_button, trigger_button

    try:
        gpio = Gpio(CONFIG["GPIO"]["pin_numbering"])
    except Exception as ex:
        raise GpioSetupError(str(ex)) from ex

    def claim(key, make):
        try:
            return make(CONFIG["GPIO"][key])
        except Exception as ex:
            raise GpioSetupError(f"{key}: {ex}") from ex

    reading_led = claim("reading_led", gpio.output)
    buzzer = claim("buzzer_pwm", gpio.output)
    start_button = claim("start_button", lambda pin: gpio.button(pin, "start"))
    trigger_button = claim("trigger_button", lambda pin: gpio.button(pin, "trigger"))


def do_beep(vol = -1):
    if vol == -1: vol = CONFIG["Buzzer"]["button_vol"]
    vol = max(0, min(100, vol))
    if vol == 0:
        return
    if buzzer_lock.acquire(blocking=False):
        try:
            if vol >= 100:
                # An active buzzer is loudest on a steady level; PWM only makes it quieter.
                buzzer.write(1)
                time.sleep(.1)
                buzzer.write(0)
            else:
                buzzer.pwm(1000, vol)
                time.sleep(.1)
                buzzer.pwm_off()
            time.sleep(.01)
        finally:
            buzzer_lock.release()


def beep_async(vol = -1):
    threading.Thread(target=do_beep, args=(vol,), daemon=True).start()


def set_reading_status(s):
   global reading_status

   if reading_status != s:
       reading_status = s
       blank_line = " " * 20
       lcd_write(0,2,blank_line)
       lcd_write(0,3,blank_line)

       reading_led.write(reading_status)


def lcd_write(x, y, text):
    """Queue text for the LCD. Returns immediately; the Display writer thread sends it."""
    display.put(x, y, text)


def show_message(line2, line3, secs=2):
    """Show a short message on rows 2-3 for a few seconds, without blocking the caller."""
    display.transient({2: line2.center(20), 3: line3.center(20)}, secs)


def clear_lcd():
    display.clear()


def update_header(unit_id=None, ip=None):
    """Row 0: unit ID on the left, IP address on the right. The IP gets the space it needs,
    so a 15-character address is never cut off."""
    with header_lock:
        if unit_id is not None: header["unit_id"] = str(unit_id)
        if ip is not None: header["ip"] = str(ip)
        ip_text = header["ip"][:20]
        room = 20 - len(ip_text) - (1 if ip_text else 0)
        unit_text = header["unit_id"][:max(room, 0)]
        lcd_write(0, 0, f"{unit_text:<{20 - len(ip_text)}}{ip_text}")


def run_int(cmd, timeout=2.0):
    """Run a shell command and return its output as an int.
    Returns None if it fails, prints something else, or takes longer than `timeout` seconds."""
    try:
        proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, text=True, start_new_session=True)
    except OSError:
        return None
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # Kill the whole pipeline (the shell and everything it started), not just the shell
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        return None
    try:
        return int(out.strip())
    except ValueError:
        return None


def sleep_until(offset=0.0, period=1):
    """Sleep until the next wall-clock time that is a multiple of `period` seconds, plus `offset`."""
    now = time.time()
    target = math.floor(now / period) * period + offset
    while target <= now:
        target += period
    time.sleep(target - now)


def local_timezone(localtime="/etc/localtime", timezone_file="/etc/timezone"):
    # /etc/localtime -> /usr/share/zoneinfo/America/New_York is what the system actually uses
    # (Trixie no longer creates /etc/timezone; an upgraded system may still have a stale one)
    try:
        target = os.readlink(localtime)
        if "zoneinfo/" in target:
            return target.split("zoneinfo/", 1)[1]
    except OSError:
        pass
    try:
        return Path(timezone_file).read_text().strip()
    except OSError:
        return time.strftime("%Z")


def timesync_check():
    global time_synced
    global gps_lock
    now = datetime.now()
    print(now.strftime("%m/%d/%Y  %H:%M:%S.%f"), flush=True)

    ntp_stratum = run_int(CONFIG["System"]["ntp_stratum"], timeout=1.0)

    if int(now.timestamp()) % 2 > 0:
        gps = run_int(CONFIG["System"]["gps_status"], timeout=1.5)
        gps_lock = "?" if gps is None else gps

    status = f"NTP:{'?' if ntp_stratum is None else ntp_stratum} GPS:{gps_lock}"
    lcd_write(0, 3, status.center(20))

    if ntp_stratum is not None and ntp_stratum > 0:
        time_synced +=1


def get_outbound_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Doesn't actually send data; used to find the local interface
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "No Network"
    finally:
        s.close()
    return ip


def refresh_network_status():
    ip = get_outbound_ip()
    if ip == "127.0.0.1": ip = "No Network"
    update_header(ip=ip)

    ntp_stratum = run_int(CONFIG["System"]["ntp_stratum"], timeout=2.0)
    lcd_write(11, 1, "?" if ntp_stratum is None else SYNC_CHARS.get(ntp_stratum, "N"))


def ema(average, value, alpha):
    return value if average is None else (alpha * value) + ((1 - alpha) * average)


def profile_code(name):
    """A short code for a reader profile: the first letter of each word ("Split Side Panels" -> "SSP")."""
    return "".join(word[0] for word in str(name).split()).upper()[:6]


def battery_field(bat_text, eta=None):
    """Row 1, cols 0-7 cycle every 10 seconds: battery % for 6 s, runtime ETA for 2 s, reader profile for 2 s.
    A slot with nothing to show (no ETA, or no profile known yet) shows the battery text instead."""
    slot = int(time.time()) % 10
    profile = reader_profile
    if slot >= 8 and profile:
        return f"P:{profile_code(profile['name']):<6}"
    if 6 <= slot < 8 and eta:
        return f"ETA:{eta}"
    return bat_text


def write_battery_status(status):
    # Write to a temp file and rename it, so PikaReader never reads a half-written file
    path = CONFIG["Battery"]["status_file"]
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as file:
        json.dump(status, file)
    os.replace(tmp_path, path)


def battery_monitor_thread():
    bus = None
    failures = 0
    next_save = time.monotonic() + BATTERY_SAVE_SECS
    next_log = time.monotonic()
    log_file = str(CONFIG["Battery"]["log_file"]).strip()

    while True:
        # Poll at mid-second, so the I2C bus the LCD shares is quiet when the clock is written on the second
        sleep_until(0.5, BATTERY_POLL_SECS)

        # 1. Read Raw Values from Sensor
        try:
            if bus is None:
                bus = smbus2.SMBus(I2C_BUS)
                init_ina237(bus, DEVICE_ADDR)
            bus_voltage, shunt_voltage = read_ina237(bus)
        except OSError as ex:
            failures += 1
            if failures == 1 or failures % 30 == 0:
                print(f"Battery monitor: INA237 read failed ({failures}x): {ex}", flush=True)
            lcd_write(0, 1, battery_field("BAT:ERR "))
            if bus is not None:
                try:
                    bus.close()
                except OSError:
                    pass
                bus = None  # re-initialise the INA237 on the next attempt
            continue

        if failures:
            print(f"Battery monitor: INA237 recovered after {failures} failed reads", flush=True)
            failures = 0

        try:
            # 2. Energy count + voltage curve -> % remaining (BatteryGauge.py)
            now = time.monotonic()
            battery_gauge.update(now, bus_voltage, abs(shunt_voltage / R_SHUNT))
            cap = battery_gauge.percent
            eta = battery_gauge.eta()

            lcd_write(0, 1, battery_field(f"BAT:{cap:>3}%", eta))
            write_battery_status({"BATTERY": cap, "RUNTIME_REMAINING": eta})

            # 3. Keep the estimate over a restart, and log for building a custom_curve
            if now >= next_save and battery_gauge.ready:
                next_save = now + BATTERY_SAVE_SECS
                save_battery_state()
            if log_file and now >= next_log and battery_gauge.ready:
                next_log = now + BATTERY_LOG_SECS
                try:
                    append_log(log_file, battery_gauge, now)
                except OSError as ex:
                    print(f"Battery monitor: can't write {log_file}: {ex}", flush=True)
        except Exception:
            traceback.print_exc()


def save_battery_state():
    state = battery_gauge.to_state() if battery_gauge is not None else None
    if state is None:
        return
    try:
        save_state(BATTERY_STATE_FILE, state)
    except OSError as ex:
        print(f"Battery monitor: can't save {BATTERY_STATE_FILE}: {ex}", flush=True)


def timecheck_abort(press=None):
    global time_synced
    print("Timecheck Abort Button Pressed!", flush=True)
    time_synced = 11


#
# The rssi is the raw rssi
# the position is if this is the top char or the bottom one.
def pwr_map(rssi, position):
    # The RSSI values are typically -80 (nothing) to -30 (really good)
    # So we will just add 85 to deal with positive numbers from 5 -> 55
    # With two characters, there are 18 possible levels (from blank to all filled)
    # and we end up with 3.125 steps per bar.

    # the code is broken into two halves for the two cells we will fill (top and bottom).
    # We calculate the total number of cells to fill and then subtract 8 for the top
    # half before we look up the char to put int that cell.

    rssi = rssi + 85 # now we are dealing with values from 5 -> 55
    cells = rssi / 3.125 # now we know how many bars to light up

    if position == "T":
        cells -= 8

    match cells:
        case x if x > 7:
            return "\x07"
        case x if x > 6:
            return "\x06"
        case x if x > 5:
            return "\x05"
        case x if x > 4:
            return "\x04"
        case x if x > 3:
            return "\x03"
        case x if x > 2:
            return "\x02"
        case x if x > 1:
            return "\x01"
        case x if x > 0:
            return "\x00"
        case _:
            return " "


def pika_request(path, method="GET", timeout=HTTP_TIMEOUT, quiet=False):
    """Send an HTTP request to http://localhost:<port>/<path> on PikaReader.
    Returns the response, or None on any failure (including an error status).
    quiet=True logs neither the response nor the failure (for the health probe)."""
    url = f"http://localhost:{CONFIG['PikaReader']['port']}/{path}"
    try:
        response = requests.request(method, url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as ex:
        if not quiet:
            print(f"PikaReader {method} /{path} failed: {ex}", flush=True)
        return None
    if not quiet:
        print(response.text, flush=True)
    return response


def trigger_button_pressed(press):
    # Runs ~10 ms after the press (once Gpio has confirmed it isn't noise). PikaReader timestamps
    # the trigger when it receives the request, so nothing may delay it: the beep runs on its own thread.
    beep_async()
    delay_ms = (time.monotonic() - press.time) * 1000
    response = pika_request("trigger")
    print(f"Trigger Button Pressed! Request sent {delay_ms:.1f} ms after the press", flush=True)
    if response is None:
        show_message("Trigger Failed", "PikaReader Offline")
        return

    try:
        timestamp = response.json()["timestamp"].split()[1]
    except (ValueError, KeyError, IndexError, AttributeError, TypeError):
        timestamp = "?"
    show_message("Trigger Pressed", timestamp)


def next_reader_profile():
    """Switch PikaReader to the reader profile after the current one (wrapping round), and show it on rows 2-3."""
    response = pika_request("profiles")
    if response is None:
        show_message("PikaReader", "Not Responding")
        return
    try:
        data = response.json()
        profiles = [p for p in data["profiles"] if p.get("id") and p.get("name")]
        ids = [p["id"] for p in profiles]
        current = data.get("current")
        target = profiles[(ids.index(current) + 1) % len(profiles)] if current in ids else profiles[0]
    except (ValueError, KeyError, IndexError, AttributeError, TypeError):
        print(f"Unexpected /profiles response: {response.text[:200]}", flush=True)
        show_message("Profiles", "Not Available")
        return

    # Show the new profile straight away: PikaReader only answers once every reader has re-applied its settings
    print(f"Changing reader profile from {current} to {target['id']}...", flush=True)
    show_message("Profile:", target["name"])
    if pika_request(f"profile/{quote(target['id'], safe='')}", "PUT", PROFILE_TIMEOUT) is None:
        show_message("Profile Change", "Failed")


def reading_button_pressed(press):
    global read_count
    global last_chip_read

    print("Reading Button Pushed!", flush=True)

    # Whether this press is a start or a stop is decided when it begins
    if reading_status:
        # Stop once the button has been held for STOP_HOLD_SECS (the beep says it's OK to let go)
        if press.held_for(STOP_HOLD_SECS):
            do_beep()
            print("Stopping Readers...", flush=True)
            show_message("Stopping", "Readers...")
            if pika_request("stop") is None:
                show_message("PikaReader", "Not Responding")

            read_count = 0
            last_chip_read = ""

    else:
        # Ignore bumps shorter than START_MIN_SECS, so they can't start the unit
        if not press.held_for(START_MIN_SECS):
            return

        if press.held_for(PROFILE_HOLD_SECS):
            # Long press: on to the next reader profile (the beep says it's OK to let go)
            do_beep()
            next_reader_profile()
        else:
            # Short press, released before PROFILE_HOLD_SECS: start reading
            do_beep()
            print("Starting Readers...", flush=True)
            show_message("Starting", "Readers...")
            if pika_request("start") is None:
                show_message("PikaReader", "Not Responding")


def port_char(status):
    if status == "Disconnected": return "X"
    if status == "Disabled": return "-"
    return "C"


def handle_status(event):
    global last_chip_read
    global read_count
    global reader_profile

    reading = bool(event.get("reading"))
    if reading_status != reading:
        set_reading_status(reading)

    if "unitID" in event:
        update_header(unit_id=event["unitID"])

    profile = event.get("profile")
    if isinstance(profile, dict) and profile.get("name"):
        reader_profile = {"id": profile.get("id"), "name": str(profile["name"])}

    readers = event.get("readers", [])

    if not reading:
        # get the status for readers
        for i in range(2):
            line = ""
            if len(readers) > i:
                r = readers[i]
                if r.get("connected"):
                    line = f"R{i + 1} READY ANT: " + "".join(port_char(s) for s in r.get("portStatus", {}).values())
                else:
                    line = f"R{i + 1} Connecting..."
            elif i == 1 and len(readers) == 1 and reader_profile:
                # A lone reader leaves row 3 free for the reader profile
                line = reader_profile["name"]

            lcd_write(0, i + 2, f"{line:20}")
        return

    # update the read count and last chip read
    if "lastChipRead" in event: last_chip_read = event["lastChipRead"]
    if "totalReads" in event: read_count = event["totalReads"]
    if read_count == 0: last_chip_read = "No Reads"
    count_text = "1M+" if read_count > 999999 else read_count

    lcd_write(12, 2, f"R#{count_text:>6}")
    lcd_write(12, 3, f"{str(last_chip_read):>8.8}")

    # update the antenna power meters
    pwr1 = ""
    pwr2 = ""
    port_stats = event.get("readerPortStats", {})

    for i in range(min(2, len(readers))):
        if i > 0:
            pwr1 = pwr1 + " "
            pwr2 = pwr2 + " "

        pwr1 = pwr1 + "R"
        pwr2 = pwr2 + f"{i + 1}"

        stats = port_stats.get(readers[i].get("name"))
        if not stats:
            continue  # a reader that just connected may not have stats yet
        strengths = stats.get("readStrength", [])
        for port, s in enumerate(stats.get("status", [])):
            strength = strengths[port] if port < len(strengths) else None
            if s == "Disconnected":
                pwr1 = pwr1 + " "
                pwr2 = pwr2 + "x"
            elif s == "Disabled" or strength is None:
                pwr1 = pwr1 + " "
                pwr2 = pwr2 + "-"
            else:
                pwr1 = pwr1 + pwr_map(strength, "T")
                pwr2 = pwr2 + pwr_map(strength, "B")

    lcd_write(0, 2, f"{pwr1:11}")
    lcd_write(0, 3, f"{pwr2:11}")


async def ws_status_monitor():
    global reader_profile
    uri = f"ws://localhost:{CONFIG["PikaReader"]["port"]}/events"
    loop = asyncio.get_running_loop()
    last_beep = 0.0

    while True:
        try:
            async with websockets.connect(uri) as websocket:
                print(f"Connected to {uri}", flush=True)

                async for message in websocket:
                    # A bad or unexpected message is logged and skipped; it doesn't drop the connection
                    try:
                        event = json.loads(message)

                        if event.get("type") == "READ":
                            now = time.monotonic()
                            if now - last_beep >= BEEP_MIN_INTERVAL:
                                last_beep = now
                                loop.run_in_executor(None, do_beep, CONFIG["Buzzer"]["read_vol"])

                        elif event.get("type") == "STATUS":
                            handle_status(event)

                    except Exception:
                        print(f"Error handling websocket message: {str(message)[:200]}", flush=True)
                        traceback.print_exc()

        # except (websockets.WebSocketException, ConnectionRefusedError):
        # There is just way too much stuff that can go wrong here....
        # So let's just sleep for a bit and retry.
        except Exception as ex:
            print(f"Exception: {ex}", flush=True)
            print("Connection lost. Reconnecting in 5 seconds...", flush=True)
            reader_profile = None  # don't show a profile PikaReader may no longer be using
            await asyncio.sleep(5)


def websocket_monitor():
    asyncio.run(ws_status_monitor())


def start_pikareader(restart_note=None):
    """Run start_cmd in its own session (so its whole process group can be killed) with its output in console_log.
    A first start truncates the log. A restart appends to it after a banner, so the crash's output is kept."""
    log_path = CONFIG["PikaReader"]["console_log"]
    try:
        log = open(log_path, "w" if restart_note is None else "a")
        if restart_note is not None:
            log.write(f"\n==== PikaReader4Pi restarting PikaReader at {datetime.now():%Y-%m-%d %H:%M:%S}"
                      f" ({restart_note}) ====\n\n")
            log.flush()
    except OSError as ex:
        print(f"Can't write {log_path} ({ex}); discarding PikaReader's console output", flush=True)
        log = subprocess.DEVNULL
    try:
        return subprocess.Popen(CONFIG["PikaReader"]["start_cmd"], shell=True,
                                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)
    finally:
        if log is not subprocess.DEVNULL:
            log.close()  # PikaReader has its own copy


def exit_reason(rc):
    """Describe start_cmd's exit status. With `exec java` in the launcher, it is the JVM's own status
    (a negative code is the signal that killed it; 128+n is the same, reported through a shell)."""
    if rc == 3:
        return "exit code 3: OutOfMemoryError (-XX:+ExitOnOutOfMemoryError)"
    sig = -rc if rc < 0 else rc - 128 if 128 < rc < 160 else None
    if sig is None:
        return f"exit code {rc}"
    try:
        name = signal.Signals(sig).name
    except ValueError:
        name = f"signal {sig}"
    if sig == signal.SIGKILL:
        return f"killed by {name} (the kernel OOM killer? see dmesg)"
    if sig == signal.SIGABRT:
        return f"killed by {name} (JVM crash: look for an hs_err_pid*.log file)"
    return f"killed by {name}"


def pikareader_group_alive(proc):
    """True while anything in PikaReader's process group (its session, from start_new_session) still runs."""
    proc.poll()  # reap our own child, so its zombie doesn't count as alive
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def kill_pikareader(proc):
    """Kill PikaReader's whole process group: SIGTERM, then SIGKILL if it hasn't gone after 10 s.
    Only our own JVM is hit, unlike stop_cmd's default `pkill java`."""
    for sig, grace in ((signal.SIGTERM, 10), (signal.SIGKILL, 5)):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            if not pikareader_group_alive(proc):
                return
            time.sleep(0.2)
    print("PikaReader's process group is still there after SIGKILL", flush=True)


def pikareader_supervisor():
    """Restart PikaReader if it exits (an OutOfMemoryError with -XX:+ExitOnOutOfMemoryError, the kernel
    OOM killer, a JVM crash) or stops answering HTTP for health_timeout seconds.
    Runs at mid-second so probes and restarts never compete with the clock write."""
    global pikareader_proc
    health_timeout = CONFIG["PikaReader"]["health_timeout"]
    proc = pikareader_proc
    started = time.monotonic()
    next_probe = started + HEALTH_GRACE_SECS
    failing_since = None    # when the HTTP probe started failing
    watch_only = False      # start_cmd returned straight away, so java can only be watched over HTTP
    restarts = 0            # restarts in a row, without a stable run between them

    while True:
        sleep_until(0.5, 2)
        if shutting_down.is_set():
            return
        now = time.monotonic()

        rc = None if watch_only else proc.poll()
        if rc is not None:
            if rc == 0 and now - started < QUICK_EXIT_SECS:
                print("PikaReader's start_cmd returned straight away: is java started in the background (&)? "
                      "Use `exec java ...` in the launcher. Until then a crash is only noticed when "
                      "HTTP stops answering.", flush=True)
                watch_only = True
                continue
            reason = exit_reason(rc)
            print(f"PikaReader exited after {now - started:.0f} s: {reason}. "
                  f"See {CONFIG['PikaReader']['console_log']}", flush=True)
            headline = "PikaReader Crashed"

        else:
            if health_timeout <= 0 or now < next_probe:
                continue
            ok = pika_request("status", timeout=HEALTH_PROBE_TIMEOUT, quiet=True) is not None
            next_probe = time.monotonic() + HEALTH_INTERVAL_SECS
            if ok:
                if failing_since is not None:
                    print(f"PikaReader is answering again after {now - failing_since:.0f} s", flush=True)
                failing_since = None
                continue
            if failing_since is None:
                failing_since = now
                print("PikaReader is not answering HTTP", flush=True)
            if now - failing_since < health_timeout:
                continue
            reason = f"not answering HTTP for {now - failing_since:.0f} s"
            print(f"PikaReader is hung ({reason}); killing it", flush=True)
            headline = "PikaReader Hung"

        if not CONFIG["PikaReader"]["auto_restart"]:
            print("auto_restart is off; leaving PikaReader stopped", flush=True)
            show_message(headline, "Not Restarting", secs=30)
            return

        # Clear out anything left in its process group (the hung JVM, or a child of the launcher) so the port is free
        kill_pikareader(proc)

        restarts = 1 if now - started >= STABLE_RUN_SECS else restarts + 1
        delay = RESTART_DELAYS[min(restarts, len(RESTART_DELAYS)) - 1]
        print(f"Restarting PikaReader in {delay} s (restart {restarts} in a row)", flush=True)
        show_message("PikaReader Crash Loop" if restarts >= 3 else headline, f"Restart in {delay}s", secs=delay)
        if shutting_down.wait(delay):
            return
        sleep_until(0.5)

        with pikareader_lock:
            if shutting_down.is_set():
                return
            proc = pikareader_proc = start_pikareader(f"restart {restarts} after {reason}")
        print("Restarted PikaReader", flush=True)
        started = time.monotonic()
        next_probe = started + HEALTH_GRACE_SECS
        failing_since = None
        watch_only = False


def stop_pikareader():
    try:
        subprocess.run(CONFIG["PikaReader"]["stop_cmd"], shell=True, timeout=10)
    except (subprocess.SubprocessError, OSError) as ex:
        print(f"Stopping PikaReader failed: {ex}", flush=True)


def handle_sigterm(signum, frame):
    # systemd stops the service with SIGTERM. Exit through the normal path so the cleanup below runs.
    sys.exit(0)


if __name__ == "__main__":
    ###
    # Main Logic:
    #
    # Start the display, then load the config file
    # Wait for a time sync
    # Start the pikatimer java service, and a thread that restarts it if it crashes or hangs
    # Start the background thread to listen for button pushes
    # Start the background thread to monitor the websocket for PikaReader
    # Start the background thread to monitor the battery
    # Loop to refresh the IP address and NTP status
    #
    # The Display writer thread owns the clock and changes it exactly on the second.
    ###

    # The LCD writer must not wait long for the GIL when the clock is due (default is 5 ms)
    sys.setswitchinterval(0.001)
    signal.signal(signal.SIGTERM, handle_sigterm)

    ###
    # Step 0: housekeeping
    # The display comes first so a config problem can be shown on it.
    if not display.start():
        print("LCD did not respond; the display writer will keep retrying.", flush=True)

    try:
        load_config()
    except Exception:
        traceback.print_exc()
        display.final({1: "Config Error".center(20), 2: CONFIG_FILE.name.center(20)})
        sys.exit(1)

    try:
        battery = CONFIG["Battery"]
        battery_curve = BatteryCurve(battery["chemistry"], battery["cells"], battery["nominal_voltage"],
                                     battery["custom_curve"])
        battery_gauge = BatteryGauge(battery_curve, battery["capacity"], battery["internal_resistance"])
        print(f"Battery: {battery_curve.describe()}, {battery_gauge.capacity_wh:g} Wh", flush=True)
    except ValueError as ex:
        traceback.print_exc()
        reason = textwrap.wrap(str(ex), 20)[:2]
        display.final({1: "Battery Config".center(20), **{2 + i: line.center(20) for i, line in enumerate(reason)}})
        sys.exit(1)

    try:
        init_gpio()
    except GpioSetupError as ex:
        traceback.print_exc()
        reason = textwrap.wrap(str(ex), 20)[:2]
        display.final({1: "GPIO Error".center(20), **{2 + i: line.center(20) for i, line in enumerate(reason)}})
        if gpio is not None:
            gpio.close()
        sys.exit(1)

    try:
        ###
        # Step 1:
        # Wait for a time sync (or a button push to skip that part)
        trigger_button.on_press = timecheck_abort
        lcd_write(0, 0, 'PikaReader'.center(20))
        lcd_write(0, 1, local_timezone().center(20))
        display.set_clock(0, 2, "%m/%d/%Y  %H:%M:%S", 20, "^")

        while time_synced < 5:
            timesync_check()
            # Run the checks at mid-second: spawning chronyc/gpscsv right on the second would
            # compete with the Display writer changing the clock on row 2
            sleep_until(0.5)

        trigger_button.on_press = None
        display.set_clock(None)

        ###
        # Step 2:
        # Start the PikaTimer java service
        clear_lcd()
        lcd_write(0,1,"Starting".center(20))
        lcd_write(0,2,"PikaReader... ".center(20))
        with pikareader_lock:
            pikareader_proc = start_pikareader()
        print("Started PikaReader!", flush=True)
        # Watches PikaReader from now on: restarts it if it exits or hangs
        threading.Thread(target=pikareader_supervisor, daemon=True).start()
        time.sleep(2)
        clear_lcd()

        ###
        # Step 3:
        # Button press handling
        #
        start_button.on_press = reading_button_pressed
        trigger_button.on_press = trigger_button_pressed
        print("Added Button Handlers", flush=True)

        ###
        # Step 4:
        # Start a background thread to connect to PikaReader's event websocket
        #
        ws_thread=threading.Thread(target=websocket_monitor,daemon=True)
        ws_thread.start()
        print("Started WebSocket Monitor", flush=True)

        ###
        # Step 5:
        # Start a background thread to monitor the battery level
        #
        # A saved estimate from a restart a few minutes ago is used if the voltage still matches it
        saved = load_state(BATTERY_STATE_FILE)
        if saved is not None and isinstance(saved.get("time"), (int, float)):
            battery_gauge.restore(saved, time.time() - saved["time"])
        bat_thread=threading.Thread(target=battery_monitor_thread, daemon=True)
        bat_thread.start()
        print("Started Battery Monitor", flush=True)

        ###
        # Step 6:
        # The clock (row 1, cols 12-19) is written by the Display writer exactly on the second.
        # This loop refreshes the IP address and NTP indicator every 10 seconds, at mid-second
        # so the shell commands never compete with the clock write.
        #
        display.set_clock(12, 1, "%H:%M:%S", 8)
        refresh_network_status()

        print("Starting Status Updater...", flush=True)
        while True:
            sleep_until(0.5, 10)
            try:
                refresh_network_status()
            except Exception:
                traceback.print_exc()

    except KeyboardInterrupt:
        print("Closing PikaReader...", flush=True)

    finally:
        print("Cleanup...", flush=True)
        # Stop the supervisor restarting PikaReader, and wait for any restart already under way
        shutting_down.set()
        with pikareader_lock:
            if pikareader_proc is not None:
                stop_pikareader()
        save_battery_state()
        display.final({1: "Goodbye!".center(20)})
        gpio.close()  # LED and buzzer off, all lines released
        print("Goodbye!", flush=True)
