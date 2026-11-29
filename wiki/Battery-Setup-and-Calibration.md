# Battery Setup and Calibration

PikaReader4Pi measures the battery with the INA237 (voltage and current, every 2 seconds). It shows the % remaining and the estimated runtime on the LCD, and passes both to PikaReader. For a good estimate it needs to know what kind of battery you have.

## 1. Tell it about your battery
In the `[Battery]` table of `~/.PikaReader4Pi.cfg`:

* **`chemistry`**: the cell type.
  * `"LiPo"`: lithium polymer packs (3.7 V per cell nominal, 4.2 V full).
  * `"Li-ion"`: NMC cylindrical cells (18650 / 21700), as in power tool, e-bike and DIY packs (3.6 V nominal, 4.2 V full).
  * `"LiFePO4"`: lithium iron phosphate (3.2 V nominal, 3.65 V full), including most "12.8 V" lithium "SLA replacement" batteries.
  * `"custom"`: your own measured curve (see calibration below).
* **`cells`**: the number of cells in series, e.g. 7 for a 24 V LiPo or 4 for a 12 V LiFePO4. If you don't know it, set `cells = 0` and put the voltage from the label in `nominal_voltage` (e.g. `12.8`). PikaReader4Pi works out the cells from that.
* **`capacity`**: the usable energy in **Wh**. If the label only gives Ah, multiply by the nominal pack voltage (e.g. 6.7 Ah x 24 V ≈ 160 Wh).
* **`internal_resistance`**: leave it at `0`, and PikaReader4Pi measures it from the load changes (for example when reading starts or stops).

The defaults (`LiPo`, `7` cells, `160` Wh) match the reference battery in the [Reference Parts List](Reference-Parts-List).

At startup, PikaReader4Pi logs what it understood, e.g. `Battery: LiPo 7S, 22.9-29.4 V, 160 Wh`. If the measured voltage doesn't fit that range, it logs a warning to check `chemistry` and `cells`.

If a setting is invalid, the LCD shows **"Battery Config"** with the reason, and PikaReader4Pi exits. Some examples:

| Message | Fix |
|---|---|
| `Unknown battery chemistry` | Use one of the names above |
| `Set cells or nominal_voltage` | Set one of them |
| `Can't tell cells from ... V: set cells` | The label voltage isn't a usual one for that chemistry: set `cells` |
| `cells must be 1-24` / `... over the INA237's 85 V` | The pack is too big for the INA237 |
| `capacity must be > 0 Wh` | Set `capacity` |
| `custom needs cells set`, `custom_curve ...` | See calibration below |

## 2. How the estimate works
* **Energy counting** does most of the work: power (volts x amps) is added up over time and compared against `capacity`. This is smooth and accurate, but only as good as the `capacity` setting.
* **The voltage** slowly corrects the count. The voltage is compensated for the drop under load, then looked up on the chemistry's voltage curve. The correction is strong where the curve is steep (nearly full or nearly empty) and weak where it is flat. On a LiFePO4 pack the voltage barely changes between about 20% and 90%, so there the estimate relies almost entirely on energy counting.
* If the voltage and the estimate disagree a lot (wrong starting point, pack swapped, charging), the estimate catches up quickly.
* The starting % comes from the battery voltage at power-on. A pack that has just come off the charger reads high for a while.
* The estimate is saved every 5 minutes and on shutdown. It is reused after a restart **only** if the restart took under 15 minutes and the voltage hasn't moved. So restarting the service keeps the estimate, while swapping the pack starts again from the voltage.
* **Runtime remaining** (`ETA:H:MM`) is the remaining energy divided by the average power over the last 5 minutes, so it doesn't jump when reading starts or stops. It shows `-:--` when there is no meaningful load, and `>10H` above 10 hours.

## 3. Calibrate with a run-down test (recommended)
The built-in curves are typical values. A single full discharge of your own pack gives you both its real usable capacity and its exact voltage curve.

1. Set a log file **on the SD card**, not in `/tmp`, because the test ends with the power being cut:
   ```
   log_file = "/home/pi/battery-run.csv"
   ```
   and restart PikaReader4Pi (`sudo systemctl restart pikareader4pi`).
2. Charge the pack fully.
3. Power up the unit and run it the way you would at a race (readers connected, reading for at least part of the time) until the battery shuts it off. A row is written and flushed to disk every minute.
4. Power the unit back up (on a charged pack or a charger) and run:
   ```
   cd ~/PikaReader4Pi
   python3 tools/battery_curve_from_log.py /home/pi/battery-run.csv
   ```
   It prints the measured settings, for example:
   ```
   capacity = 152.3
   chemistry = "custom"
   cells = 7
   custom_curve = [[3.301, 0], [3.598, 2], ...]
   ```
5. Paste those lines into the `[Battery]` table of `~/.PikaReader4Pi.cfg`, replacing the existing `capacity`, `chemistry`, `cells` and `custom_curve` lines. Then set `log_file = ""` again and restart PikaReader4Pi.

Notes:
* The log can hold several runs. The tool uses the last one, or pick one with `--run N` (0 = first). `--cells N` and `--r MOHM` override the cell count and pack resistance taken from the log.
* For an accurate curve, the run must start fully charged and end when the unit shuts off. The tool warns you if the run didn't start near full.
