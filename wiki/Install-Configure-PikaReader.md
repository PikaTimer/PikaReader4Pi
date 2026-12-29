# Install / Configure PikaReader

[PikaReader](https://github.com/PikaTimer/PikaReader) is the Java application that talks to the RFID readers, stores the chip reads and serves them to the timing software. PikaReader4Pi is only the front panel. It starts PikaReader and talks to it over HTTP and a websocket on `localhost`.

PikaReader4Pi needs **PikaReader 1.0 or newer**, because it uses PikaReader's reader profiles, status and trigger API. [UART reader modules](GPIO-Wiring#uart-reader-modules) need v1.0_rc2 or newer.

The automated installer (see [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI)) does all of this page for you:
* It downloads the PikaReader release jar into `/opt/pikareader/lib`.
* It writes the launcher `/opt/pikareader/bin/PikaReader.sh` (Serial GC, a heap sized for the Pi's RAM, `-XX:+ExitOnOutOfMemoryError`, logs in `/opt/pikareader/logs`).
* It writes PikaReader's config `/opt/pikareader/config/PikaReader.toml`, with the unit ID, the readers and the battery status file. The tag reads go in `/opt/pikareader/db`.

## 1. Download and install PikaReader

> **TODO:** where to download PikaReader 1.0+ (release jar / package), and the steps to install it into `/opt/pikareader`.

PikaReader needs **Java 21 or newer**. Use Java 25 on Trixie (installed in [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI)).

PikaReader4Pi assumes PikaReader is installed in `/opt/pikareader` and starts it with the launcher script `/opt/pikareader/bin/PikaReader.sh`. If you install it elsewhere, change `start_cmd` in `~/.PikaReader4Pi.cfg` (see [Install / Configure PikaReader4Pi](Install-Configure-PikaReader4Pi)).

PikaReader runs as the same user as PikaReader4Pi, so that user must be able to read the install directory and write PikaReader's data and config files.

## 2. The launcher script
PikaReader4Pi watches the PikaReader process. If it exits, or stops answering HTTP for `health_timeout` seconds (60 by default), PikaReader4Pi restarts it. For that to work, the launcher must:
* run java **in the foreground with `exec`**, not in the background with `&`, so PikaReader4Pi sees the JVM exit;
* pass `-XX:+ExitOnOutOfMemoryError`, so that an OutOfMemoryError ends the JVM (exit code 3), instead of leaving it running half-broken;
* set the heap size with `-Xmx`.

For example, `/opt/pikareader/bin/PikaReader.sh`:
```sh
#!/bin/sh
export MALLOC_ARENA_MAX=2
cd /opt/pikareader || exit 1
exec java -XX:+UseSerialGC \
     -Xms256m -Xmx256m -Xmn64m -XX:+AlwaysPreTouch -XX:+UseCompactObjectHeaders \
     -XX:MaxMetaspaceSize=128m -XX:ReservedCodeCacheSize=64m -XX:MaxDirectMemorySize=64m \
     -XX:+ExitOnOutOfMemoryError -XX:ErrorFile=/opt/pikareader/logs/hs_err_%p.log \
     -Xlog:gc*:file=/opt/pikareader/logs/gc.log:time,uptime:filecount=3,filesize=5m \
     -jar lib/PikaReader.jar "$@"
```
These are the settings `setup.sh` uses, from [PikaReader's README](https://github.com/PikaTimer/PikaReader#recommended-jvm-settings), for a Pi with 2 GB of RAM or more:
* **Java 21:** leave out `-XX:+UseCompactObjectHeaders`. It needs Java 25 or newer (the version on Trixie), and Java 21 won't start with it.
* **1 GB Pi:** use `-Xms192m -Xmx192m -Xmn48m`.
* **Several timing clients rewinding a large day of reads at the same time:** use `-Xms384m -Xmx384m -Xmn96m`.
* `/opt/pikareader/logs` must exist and be writable by the user PikaReader runs as. Java won't start if it can't open the GC log.

Make it executable: `chmod 755 /opt/pikareader/bin/PikaReader.sh`.

If the launcher returns straight away (java was put in the background), PikaReader4Pi logs a warning. From then on it can only notice a hang or crash when HTTP stops answering.

**Don't set up PikaReader as its own systemd service.** PikaReader4Pi starts it once the clock is synced, and stops it on shutdown (with `stop_cmd`, `pkill java` by default).

## 3. Configure PikaReader

PikaReader's config file is `~/.PikaReader.toml`, in the home directory of the user that runs it. To keep it somewhere else, add `-DCONFIG=/path/to/PikaReader.toml` to the `java` line in the launcher, before `-jar` (`setup.sh` uses `/opt/pikareader/config/PikaReader.toml`). PikaReader writes a default file, with comments, the first time it runs.

You can change the unit ID, the readers and other basic settings on PikaReader's Settings page, `http://<pi address>:8080/settings/`. Or stop PikaReader and edit the file:
```toml
UnitID = "PR4-04"
StatusFile = "/tmp/pikareader.status"   # the battery level, from PikaReader4Pi

[Reader]
Region = "Auto"

# A network reader: IMPINJ or ZEBRA
[[Reader.Readers]]
Index = 1
Type = "IMPINJ"
IP = "192.0.2.10"
"Power Level" = "High"
```
Add a `[[Reader.Readers]]` section for each reader, with its own `Index`. The IP addresses are the ones from [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI#reader-network-setup).

PikaReader's [Gory Details](https://github.com/PikaTimer/PikaReader/blob/master/Gory%20Details.md) describe every reader setting, and how to write your own [reader profiles](https://github.com/PikaTimer/PikaReader/blob/master/Gory%20Details.md#reader-profiles).

### UART reader modules (experimental)
A [module on a serial port](GPIO-Wiring#uart-reader-modules) has a `Device` instead of an `IP`:
```toml
[[Reader.Readers]]
Index = 1
Type = "THINGMAGIC"             # or TSL, or CHAFON
Device = "/dev/ttyAMA4"
"Power Level" = "Low"
"Antenna Config" = { 3 = "Disabled", 4 = "Disabled" }
"Module Region" = "NA"          # THINGMAGIC only
```
* **`Device`**: see the table in [UART Reader Modules](Prepping-the-Raspberry-PI#uart-reader-modules). It depends on the connector and on the Pi model.
* **`Power Level`**: start with `Low`, and test with your own antennas and tags before a race.
* **`Antenna Config`**: disable every port without an antenna. Reading on an open port can damage the module.
* **`Module Region`**: a ThingMagic module doesn't transmit until it has a region, and `Region = "Auto"` doesn't give it one. Use ThingMagic's names, such as `NA`, `EU3`, `EU4`, `AU` or `JP`. An M6e Nano in North America probably needs `NA2`. You can leave the setting out if a region is saved in the module. TSL and Chafon modules use the region that was set with the maker's software.

See [UART (Serial) Reader Modules](https://github.com/PikaTimer/PikaReader/blob/master/Gory%20Details.md#uart-serial-reader-modules) in Gory Details for the other settings.

### Settings that PikaReader4Pi depends on
* **HTTP port**: PikaReader4Pi expects port 8080. If PikaReader uses another port, set `port` in the `[PikaReader]` table of `~/.PikaReader4Pi.cfg` to match.
* **Unit ID**: shown at the top left of the LCD. Keep it short (e.g. `PR4-04`), because the IP address shares the line. The installer defaults it to the hostname in upper case.
* **Reader profiles**: holding the start button while stopped steps through PikaReader's profiles in PikaReader's order. The LCD shows a short code made of the first letter of each word of the profile's name ("Split Side Panels" shows as `P:SSP`). Pick names that give distinct codes. You need at least two profiles for the profile button to be useful.
* **Battery status**: every 2 seconds PikaReader4Pi writes `{"BATTERY": <percent>, "RUNTIME_REMAINING": "H:MM"}` to `/tmp/pikareader.status` (the `status_file` setting in `[Battery]`), so PikaReader can report the unit's battery level. If PikaReader reads it from a different path, change `status_file` to match.

## 4. Test it
Before setting up PikaReader4Pi, run the launcher by hand and check that PikaReader starts, that it connects to the readers, and that its web UI answers at `http://<pi address>:8080/`. Stop it again (Ctrl-C, or `pkill java` from another shell) before you continue.

# Next Step
Continue with [Install / Configure PikaReader4Pi](Install-Configure-PikaReader4Pi).
