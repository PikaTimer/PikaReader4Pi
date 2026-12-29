## Powering On and Off
The power switch turns the unit on or off.

It takes about 30 seconds to boot the OS and start PikaReader4Pi. At startup the LCD shows the time-sync screen:
```
     PikaReader
  America/Denver
11/28/2026  14:05:09
    NTP:1 GPS:3
```
* Row 1 is the timezone the clock uses.
* Row 3 shows the NTP stratum (1 = GPS, 8 = local clock / RTC, 0 = not synced) and the GPS fix mode (0/1 = no fix, 2 = 2D fix, 3 = 3D fix).

PikaReader4Pi waits for a time sync (the stratum must be above 0 for 5 checks in a row, so at least 5 seconds) before it starts PikaReader. **Press the trigger button to skip the wait**, e.g. if you know the clock is good but the unit can't sync. The LCD then shows "Starting PikaReader..." for a couple of seconds, followed by the normal display.

To power off, just turn off the power switch. The filesystem is journaled, so this is safe (see [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI)). The LCD shows "Goodbye!" only when the software is stopped cleanly (e.g. `sudo systemctl stop pikareader4pi`).

## The Start/Stop Button
What a press does depends on whether the readers are reading when you press it. The buzzer beeps when the action happens.

### Starting the readers
While stopped, **press and release** the button (shorter than ¾ second). Reading starts when you let go. Very short bumps (under 1/20 of a second) are ignored, so the unit can't be started by accident.

### Switching the reader profile
While stopped, **press and hold** the button. After ¾ second it beeps: let go. PikaReader4Pi switches PikaReader to the next reader profile (after the last one it goes back to the first), and the LCD shows "Profile:" and the new profile's name.
* Each press moves one profile on. Hold again for the next one.
* The readers can take up to 30 seconds to apply a new profile. Presses made meanwhile are carried out in turn afterwards.
* You can't change profiles while reading.

### Stopping the readers
While reading, **press and hold** the button for 2 seconds. The readers stop as soon as it beeps; you don't have to let go first. Shorter presses while reading do nothing, so you can't stop the readers by accident.

The LED on the button is lit while the readers are reading.

## Trigger
Press the trigger button (if fitted) to record a trigger in the chip feed, e.g. for a start gun. It beeps, and the LCD shows "Trigger Pressed" and the time PikaReader recorded. You can also record a trigger from PikaReader's web UI.

## LCD Display
```
PR4-04  192.168.1.50
BAT: 87%   G14:05:09
R1 READY ANT: CCX-
R2 READY ANT: CC--
```

### Unit Information (rows 0-1)
* **Unit Name** (top left): PikaReader's unit ID (e.g. "PR4-04").
* **IP Address** (top right): the unit's IP address, or "No Network" if there is no network connection.
* **Battery / Runtime / Profile** (row 1, left). This cycles every 10 seconds:
  * `BAT:nnn%`, the battery level, for 6 seconds (`BAT:ERR` means the battery monitor can't be read);
  * `ETA:H:MM`, the estimated runtime remaining, for 2 seconds (`-:--` with no meaningful load, `>10H` above 10 hours);
  * `P:<code>`, the current reader profile, for 2 seconds. The code is the first letter of each word of the profile name, so "Split Side Panels" shows as `P:SSP`.
* **Clock source and time** (row 1, right): the clock source indicator, then the time of day as HH:MM:SS. The clock changes exactly on the second, so units synced to GPS change together.
  * **G**: GPS (NTP stratum 1)
  * **N**: network NTP server
  * **L**: local clock / RTC (no GPS or network sync)
  * **X**: not synced. The clock should be considered inaccurate.
  * **?**: unknown (the time-sync status could not be read)

### Reader Status (rows 2-3)
The bottom two rows show the status of up to two connected readers, with up to 4 ports each.

**Idle (not reading):** one line per reader, "R1" or "R2" followed by its status:
* `R1 Connecting...`: PikaReader is connecting to the reader.
* `R1 READY ANT: CCX-`: the reader is ready, with one letter per antenna port (a reader module with one or two ports has only one or two letters):
    * **C**: antenna connected
    * **X**: antenna disconnected
    * **-**: port disabled
    * **?**: not known yet. Only [UART reader modules](GPIO-Wiring#uart-reader-modules) show this, until PikaReader has checked the port or read a tag on it

With only one reader, the bottom row shows the current reader profile's name.

**Reading:**
```
R▃▁         R# 12345
1██x-       01234567
```
* **Power meters** (left): a two-row bar for each antenna port showing its read strength, from one line (weak, -80 dBm) to two full blocks (strong, -45 dBm or better). It is blank below -80 dBm. The bars follow a stacked "R1" label. With a second reader there is a stacked "R2" and a second set of bars. An `x` below a port means its antenna is disconnected. A `-` means the port is disabled or has no reads yet. A port whose status isn't known yet is blank.
* **Read count** (right, row 2): `R#` and the total number of reads, or `1M+` once there are more than 999,999.
* **Last chip** (right, row 3): the first 8 characters of the last chip read, or "No Reads".

The buzzer beeps for chip reads (up to about 8 beeps a second).

### Messages
Messages appear on the bottom two rows for a few seconds, then the normal display comes back.

| Message | Meaning |
|---|---|
| Starting Readers... / Stopping Readers... | The start/stop button was pressed |
| Profile: *name* | Switching to that reader profile |
| Profile Change Failed | PikaReader did not accept the profile change |
| Profiles Not Available | PikaReader did not return a usable profile list |
| PikaReader Not Responding | PikaReader did not answer the start, stop or profile request |
| Trigger Pressed *time* | The trigger was recorded at that time |
| Trigger Failed / PikaReader Offline | The trigger could not be sent to PikaReader |
| PikaReader Crashed / Restart in *N*s | PikaReader exited; it is restarted automatically after *N* seconds |
| PikaReader Hung / Restart in *N*s | PikaReader stopped answering for a minute; it is restarted automatically |
| PikaReader Crash Loop / Restart in *N*s | PikaReader has crashed 3 or more times in a row. The wait grows each time, up to 60 s. Check the logs ([Troubleshooting](Troubleshooting)) |
| ... Not Restarting | Automatic restart is turned off (`auto_restart = false`) |

If PikaReader was reading when it crashed, it goes back into reading mode by itself after the restart.

These messages fill the whole screen and mean PikaReader4Pi has stopped:

| Message | Meaning |
|---|---|
| Config Error | `~/.PikaReader4Pi.cfg` could not be read. Check it for typos |
| Battery Config *reason* | A `[Battery]` setting is wrong (see [Battery Setup and Calibration](Battery-Setup-and-Calibration)) |
| GPIO Error *reason* | A `[GPIO]` pin setting is wrong (see [GPIO Wiring](GPIO-Wiring)) |
| Goodbye! | PikaReader4Pi was shut down cleanly |
