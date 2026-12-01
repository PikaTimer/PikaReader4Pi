# PikaReader4Pi

## Introduction
PikaReader4Pi is a Python application that gives a Raspberry Pi a physical user interface for a local [PikaReader](https://github.com/PikaTimer/PikaReader) instance: a start/stop button, a trigger button, a "reading" LED, a buzzer, a 20x4 LCD status display, and a battery monitor.

From the buttons you can start and stop the readers, switch reader profiles and record a trigger. The LCD shows the unit name, IP address, battery level and runtime remaining, clock source, antenna status and live read-strength meters. PikaReader4Pi also starts PikaReader at boot and restarts it automatically if it crashes or hangs.

The reference build described in this wiki is a standalone reader with:
* a self-contained battery power system,
* an isolated network for the RFID reader(s), and
* GPS-based time sync, with an RTC as backup.

The design scales and can be adapted to your use case (a bigger or smaller battery, multiple readers, etc).

## Building a unit
Follow these pages in order:

1. [Reference Parts List](Reference-Parts-List)
2. [Power Wiring](Power-Wiring)
3. [GPIO Wiring](GPIO-Wiring)
4. [Prepping the Raspberry Pi](Prepping-the-Raspberry-PI)
5. [Install / Configure PikaReader](Install-Configure-PikaReader)
6. [Install / Configure PikaReader4Pi](Install-Configure-PikaReader4Pi)
7. [Battery Setup and Calibration](Battery-Setup-and-Calibration)

## Using and maintaining a unit
* [Using the Reader](Using-the-Reader)
* [Troubleshooting](Troubleshooting)
* [Completed Unit Photos](PikaReader4Pi-Completed-Unit-Photos)
