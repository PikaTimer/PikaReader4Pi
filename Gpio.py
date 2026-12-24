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
# Gpio: the buttons, LED and buzzer, using lgpio directly.
#
# Raspberry Pi OS Trixie no longer has RPi.GPIO; "import RPi.GPIO" there is the
# rpi-lgpio shim. The shim turns bouncetime into lgpio's debounce (an edge is only
# reported after no further edge for bouncetime, so 500 ms late), and it drops the
# level and kernel timestamp that lgpio gives with every edge. Using lgpio directly:
#   * every edge arrives ~1 ms after it happens, with its level and kernel timestamp;
#   * debouncing is done here. A press counts from its first edge once the line is
#     still low CONFIRM_SECS later; a release counts once the line has stayed high
#     RELEASE_SECS. Hold times are exact, and a trigger goes out ~10 ms after the press;
#   * handlers run on a worker thread per button, never on lgpio's callback thread
#     (which serves every pin, one event at a time).

import glob
import logging
import queue
import threading
import time

import lgpio

log = logging.getLogger(__name__)

# Physical header pin -> BCM GPIO number (40-pin header; the ID EEPROM pins 27/28 are left out)
BOARD_TO_BCM = {
    3: 2, 5: 3, 7: 4, 8: 14, 10: 15, 11: 17, 12: 18, 13: 27, 15: 22, 16: 23,
    18: 24, 19: 10, 21: 9, 22: 25, 23: 11, 24: 8, 26: 7, 29: 5, 31: 6, 32: 12,
    33: 13, 35: 19, 36: 16, 37: 26, 38: 20, 40: 21,
}

CONFIRM_SECS = 0.010      # a press counts if the line is still low this long after its first edge
SETTLE_SECS = 0.005       # ...if it's high but bounced within this long, look again
MAX_CONFIRM_SECS = 0.050  # ...for at most this long
RELEASE_SECS = 0.030      # a release counts once the line has stayed high this long

_HEADER_GPIO_CHIPS = ("rp1-gpio", "bcm2711-gpio", "bcm2835-gpio")  # Pi 5, Pi 4, older Pis


def find_gpiochip():
    """Number of the gpiochip that drives the 40-pin header."""
    for path in sorted(glob.glob("/sys/bus/gpio/devices/gpiochip*")):
        try:
            with open(f"{path}/of_node/compatible", "rb") as f:
                compatible = f.read().decode(errors="ignore")
        except OSError:
            continue
        if any(chip in compatible for chip in _HEADER_GPIO_CHIPS):
            return int(path.rsplit("gpiochip", 1)[1])
    return 0


def _to_mono(timestamp):
    """An lgpio edge timestamp (ns) as time.monotonic() seconds.
    Current kernels stamp edges with CLOCK_MONOTONIC; older ones used the epoch."""
    now = time.monotonic_ns()
    if 0 <= now - timestamp < 10_000_000_000:
        return timestamp / 1e9
    offset = time.time_ns() - now
    if 0 <= now + offset - timestamp < 10_000_000_000:
        return (timestamp - offset) / 1e9
    return now / 1e9


def _after(when, fn, *args):
    """Call fn(*args) on a timer thread at time.monotonic() == when."""
    timer = threading.Timer(max(0.0, when - time.monotonic()), fn, args)
    timer.daemon = True
    timer.start()


class Press:
    """One button press. `time` is the kernel time of its first edge, on the time.monotonic() clock."""

    def __init__(self, t):
        self.time = t
        self.release_time = None
        self._rising = None  # a rising edge that may turn out to be the release
        self._released = threading.Event()

    def held_for(self, secs):
        """Wait until the button has been held `secs` seconds since the press and return True.
        Returns False as soon as it's released before then."""
        deadline = self.time + secs
        remaining = deadline - time.monotonic()
        if remaining > 0:
            self._released.wait(remaining)
        # A rising edge just before the deadline may still be confirming as the release
        rising = self._rising
        if self.release_time is None and rising is not None and rising < deadline:
            self._released.wait(max(0.0, rising + RELEASE_SECS + 0.010 - time.monotonic()))
        return self.release_time is None or self.release_time - self.time >= secs

    def _release(self, t):
        self.release_time = t
        self._released.set()


class Output:
    def __init__(self, handle, bcm, level=0):
        self._h = handle
        self.bcm = bcm
        lgpio.gpio_claim_output(handle, bcm, level)

    def write(self, level):
        lgpio.gpio_write(self._h, self.bcm, 1 if level else 0)

    def pwm(self, frequency, duty_cycle):
        """Software PWM (lgpio's timing thread); duty cycle 0-100."""
        lgpio.tx_pwm(self._h, self.bcm, frequency, duty_cycle)

    def pwm_off(self):
        lgpio.tx_pwm(self._h, self.bcm, 0, 0)
        lgpio.gpio_write(self._h, self.bcm, 0)

    def close(self):
        try:
            self.pwm_off()
        except Exception:
            pass
        try:
            lgpio.gpio_free(self._h, self.bcm)
        except Exception:
            pass


class Button:
    """A push button between a GPIO and ground, using the internal pull-up (pressed = low).

    Set `on_press` to a function taking a Press; it runs on this button's own worker
    thread, so it may block (e.g. call press.held_for() or make an HTTP request).
    """

    def __init__(self, handle, bcm, name=""):
        self._h = handle
        self.bcm = bcm
        self.name = name or f"GPIO{bcm}"
        self.on_press = None

        self._lock = threading.Lock()
        self._level = 1
        self._last_edge = 0.0
        self._candidate = None  # time of the first edge of a press that is being confirmed
        self._press = None      # the confirmed press while the button is down
        self._queue = queue.Queue()

        lgpio.gpio_claim_alert(handle, bcm, lgpio.BOTH_EDGES, lgpio.SET_PULL_UP)
        self._level = lgpio.gpio_read(handle, bcm)
        self._callback = lgpio.callback(handle, bcm, lgpio.BOTH_EDGES, self._edge)
        self._worker = threading.Thread(target=self._run, name=f"button-{self.name}", daemon=True)
        self._worker.start()

    def _edge(self, chip, gpio, level, timestamp):
        # Runs on lgpio's callback thread, which serves every pin: keep it short, and never
        # let an exception escape (it would stop lgpio delivering any more edges).
        try:
            if level not in (0, 1):
                return  # watchdog report, not an edge
            t = _to_mono(timestamp)
            with self._lock:
                self._level = level
                self._last_edge = t
                press = self._press
                if level == 0:
                    if press is not None:
                        press._rising = None  # bounced back low: not released after all
                    elif self._candidate is None:
                        self._candidate = t
                        _after(t + CONFIRM_SECS, self._confirm_press, t)
                elif press is not None:
                    press._rising = t
                    _after(t + RELEASE_SECS, self._confirm_release, t)
        except Exception:
            log.exception(f"{self.name} button: edge handler failed")

    def _confirm_press(self, t):
        with self._lock:
            if self._candidate != t:
                return
            now = time.monotonic()
            if self._level != 0:
                if now - self._last_edge < SETTLE_SECS and now - t < MAX_CONFIRM_SECS:
                    _after(now + SETTLE_SECS, self._confirm_press, t)  # still bouncing; look again
                else:
                    self._candidate = None  # a glitch, or already released
                return
            self._candidate = None
            press = self._press = Press(t)
        self._queue.put(press)

    def _confirm_release(self, t):
        with self._lock:
            press = self._press
            if press is None or self._level != 1 or self._last_edge != t:
                return  # it bounced again since; the later edge has its own check
            self._press = None
        press._release(t)

    def _run(self):
        while True:
            press = self._queue.get()
            if press is None:
                return
            handler = self.on_press
            if handler is None:
                continue
            try:
                handler(press)
            except Exception:
                log.exception(f"{self.name} button: press handler failed")

    def close(self):
        try:
            self._callback.cancel()
        except Exception:
            pass
        self._queue.put(None)
        try:
            lgpio.gpio_free(self._h, self.bcm)
        except Exception:
            pass


class Gpio:
    """The header's GPIO chip. Pin numbers are physical header pins ("board") or BCM GPIO numbers ("bcm")."""

    def __init__(self, numbering="board", chip=None):
        numbering = str(numbering).lower()
        if numbering not in ("board", "bcm"):
            raise ValueError(f'pin_numbering must be "board" or "bcm", not "{numbering}"')
        self.numbering = numbering
        self.chip = find_gpiochip() if chip is None else chip
        self.handle = lgpio.gpiochip_open(self.chip)
        self._parts = []

    def bcm(self, pin):
        """The BCM GPIO number for a configured pin."""
        pin = int(pin)
        if self.numbering == "bcm":
            if 0 <= pin <= 27:
                return pin
            raise ValueError(f"GPIO{pin} is not on the header")
        if pin in BOARD_TO_BCM:
            return BOARD_TO_BCM[pin]
        raise ValueError(f"pin {pin} is not a GPIO")

    def output(self, pin, level=0):
        part = Output(self.handle, self.bcm(pin), level)
        self._parts.append(part)
        return part

    def button(self, pin, name=""):
        part = Button(self.handle, self.bcm(pin), name)
        self._parts.append(part)
        return part

    def close(self):
        """Stop the buttons, set the outputs low and release every line."""
        for part in reversed(self._parts):
            part.close()
        self._parts = []
        try:
            lgpio.gpiochip_close(self.handle)
        except Exception:
            pass
