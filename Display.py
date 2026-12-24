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
# Display: the only code that talks to the 20x4 LCD.
#
# Other threads call put() / transient() / clear(), which only update an
# in-memory copy of the screen and return immediately. One writer thread sends
# the characters that changed to the LCD.
#
# The writer also owns the clock field and changes it exactly on the second, so
# several GPS/PPS-synced units change digits together on video:
#   * No other LCD traffic is sent in the last GUARD seconds before a second boundary
#     (a write only starts if it will finish before then).
#   * The cursor is parked on the clock digit that is about to change.
#   * The writer sleeps in shrinking steps until SPIN seconds before the boundary
#     (so a late wake-up can't overshoot it), busy-waits the rest, and then sends
#     that one character (~0.4 ms on a 100 kHz I2C bus).
# The time between each boundary and the end of that write is logged every
# STATS_SECS seconds at debug level (p50 / p99 / max), so the precision can be checked on the Pi.

import logging
import math
import threading
import time

import LCD2004

COLS = 20
ROWS = 4

GUARD = 0.030         # keep the LCD idle this long before each second boundary
SPIN = 0.002          # busy-wait this last stretch rather than trust sleep() to wake on time
BYTE_SECS = 0.00009   # time per I2C byte at the Pi's default 100 kHz, used to keep writes out of GUARD
REFRESH_SECS = 10     # repaint the whole screen this often, to undo any corruption
RESYNC_EVERY = 6      # ... and re-sync the controller's 4-bit mode on every Nth repaint
CHUNK_CHARS = 20      # max characters per I2C transaction outside the clock window
STATS_SECS = 600      # how often to log the clock timing statistics
MAX_LATE = 0.5        # if the writer is this late for a second, skip it rather than show it late


log = logging.getLogger(__name__)


class Display:
    def __init__(self, lcd=LCD2004, addr=0x27, backlight=1, glyphs=()):
        self._lcd = lcd
        self._addr = addr
        self._backlight = backlight
        self._glyphs = list(glyphs)  # custom characters 0-7, reloaded whenever the LCD is re-initialised

        self._mu = threading.Lock()  # guards everything below that other threads change
        self._desired = self._blank_grid()
        self._overlay = None  # ({row: 20-char text}, monotonic expiry time)
        self._clock = None    # (x, y, strftime format, width, align)
        self._closing = False
        self._invalidate_req = False

        # Only the writer thread touches these
        self._actual = self._unknown_grid()  # what the LCD shows; None = unknown
        self._next_refresh = time.monotonic() + REFRESH_SECS
        self._refresh_count = 0
        self._failures = 0
        self._last_err_log = 0.0
        self._wrote = False
        self._offsets = []
        self._skipped = 0
        self._stats_start = time.monotonic()

        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = None

    # ---- API used by the rest of the app (any thread) -------------------------

    def start(self):
        """Initialise the LCD and start the writer thread. Returns False if the LCD didn't respond
        (the writer keeps retrying in the background)."""
        ok = self._hw_init()
        self._thread = threading.Thread(target=self._run, name="lcd-writer", daemon=True)
        self._thread.start()
        return ok

    def put(self, x, y, text):
        """Place text at column x, row y. Text past column 19 is dropped."""
        x = min(max(int(x), 0), COLS - 1)
        y = min(max(int(y), 0), ROWS - 1)
        text = str(text)[:COLS - x]
        if not text:
            return
        with self._mu:
            if self._closing:
                return
            self._desired[y][x:x + len(text)] = text
        self._wake.set()

    def transient(self, lines, secs=2.0):
        """Show {row: text} on top of the normal content for `secs` seconds.

        put() keeps updating the rows underneath, so the latest content is back
        as soon as the message expires. The clock field is never covered.
        """
        rows = {min(max(int(y), 0), ROWS - 1): f"{str(text):<{COLS}.{COLS}}" for y, text in lines.items()}
        with self._mu:
            if self._closing:
                return
            self._overlay = (rows, time.monotonic() + secs)
        self._wake.set()

    def clear(self):
        """Blank the whole screen (except the clock field, if one is set)."""
        with self._mu:
            if self._closing:
                return
            self._desired = self._blank_grid()
            self._overlay = None
        self._wake.set()

    def set_clock(self, x, y=0, fmt="%H:%M:%S", width=8, align="<"):
        """Have the writer show the local time at (x, y), changing exactly on the second.
        `align` is '<', '^' or '>'. Pass x=None to remove the clock."""
        clock = None if x is None else (int(x), int(y), fmt, int(width), align)
        with self._mu:
            self._clock = clock
        self._wake.set()

    def invalidate(self):
        """Repaint the whole screen from scratch."""
        self._invalidate_req = True
        self._wake.set()

    def final(self, lines=None, timeout=2.0):
        """Show only `lines` ({row: text}), stop the writer and ignore any further updates."""
        with self._mu:
            self._clock = None
            self._overlay = None
            self._desired = self._blank_grid()
            for y, text in (lines or {}).items():
                text = str(text)[:COLS]
                self._desired[y][:len(text)] = text
            self._closing = True
        self._stop.set()
        self._wake.set()
        if self._thread is not None:
            self._thread.join(timeout)

    # ---- Writer thread ---------------------------------------------------------

    @staticmethod
    def _blank_grid():
        return [[" "] * COLS for _ in range(ROWS)]

    @staticmethod
    def _unknown_grid():
        return [[None] * COLS for _ in range(ROWS)]

    def _hw_init(self):
        ok = self._lcd.init(self._addr, self._backlight)
        if ok:
            try:
                for location, pattern in enumerate(self._glyphs):
                    self._lcd.create_char(location, pattern)
            except OSError:
                ok = False
        self._actual = self._blank_grid() if ok else self._unknown_grid()  # init() clears the screen
        return ok

    def _run(self):
        while not self._stop.is_set():
            try:
                self._cycle()
                if self._wrote and self._failures:
                    log.info(f"LCD recovered after {self._failures} failed writes")
                    self._failures = 0
            except OSError as ex:
                self._io_error(ex)
            except Exception:
                log.exception("LCD writer error")
                time.sleep(0.5)
        try:
            self._flush(limit=None)
        except OSError as ex:
            log.warning(f"LCD final write failed: {ex}")

    def _io_error(self, ex):
        self._failures += 1
        self._actual = self._unknown_grid()
        now = time.monotonic()
        if self._failures == 1 or now - self._last_err_log >= 60:
            log.warning(f"LCD write failed ({self._failures}x): {ex}")
            self._last_err_log = now
        self._stop.wait(min(5.0, 0.25 * self._failures))
        if self._failures >= 2 and not self._stop.is_set():
            self._hw_init()

    def _cycle(self):
        """Send ordinary updates until just before the next second, then write the clock on the second."""
        self._wrote = False
        boundary = math.floor(time.time()) + 1
        self._maybe_refresh()

        while not self._stop.is_set():
            deadline = boundary - GUARD if self._clock else boundary  # set_clock() may be called meanwhile
            if time.time() >= deadline:
                break
            self._expire_overlay()
            self._wake.clear()
            runs = self._pending_runs(CHUNK_CHARS)
            if not runs:
                self._wake.wait(self._wait_time(deadline))
                continue
            if time.time() + self._wire_secs(runs) >= deadline:
                # Not enough time before the clock write; the rest goes out after the second
                self._stop.wait(max(deadline - time.time(), 0.0))
                break
            self._send_runs(runs)

        clock = self._clock
        if clock and not self._stop.is_set():
            self._write_clock(clock, boundary)

    def _maybe_refresh(self):
        mono = time.monotonic()
        if not self._invalidate_req and mono < self._next_refresh:
            return
        self._invalidate_req = False
        self._next_refresh = mono + REFRESH_SECS
        self._refresh_count += 1
        if self._refresh_count % RESYNC_EVERY == 0:
            self._lcd.resync()
        self._actual = self._unknown_grid()

    def _expire_overlay(self):
        with self._mu:
            if self._overlay and time.monotonic() >= self._overlay[1]:
                self._overlay = None

    def _wait_time(self, deadline):
        wait = deadline - time.time()
        with self._mu:
            if self._overlay:
                wait = min(wait, self._overlay[1] - time.monotonic())
        return max(wait, 0.0)

    @staticmethod
    def _clock_text(clock, t):
        _, _, fmt, width, align = clock
        return f"{time.strftime(fmt, time.localtime(t)):{align}{width}.{width}}"

    def _pending_runs(self, limit):
        """Runs of characters that differ from what's on the LCD, up to about `limit` characters."""
        runs, total = [], 0
        with self._mu:
            clock = self._clock
            overlay = self._overlay[0] if self._overlay else {}
            target = [list(overlay[y]) if y in overlay else list(self._desired[y]) for y in range(ROWS)]
        if clock:
            # Outside the second-boundary write, the clock field just shows the current second.
            x0, cy, _, width, _ = clock
            text = self._clock_text(clock, math.floor(time.time()))
            for i, ch in enumerate(text):
                if x0 + i < COLS:
                    target[cy][x0 + i] = ch

        for y in range(ROWS):
            want, have = target[y], self._actual[y]
            x = 0
            while x < COLS:
                if want[x] == have[x]:
                    x += 1
                    continue
                start = x
                while x < COLS and want[x] != have[x]:
                    x += 1
                if limit is not None and runs and total + (x - start) > limit:
                    return runs
                runs.append((start, y, "".join(want[start:x])))
                total += x - start
        return runs

    @staticmethod
    def _wire_secs(runs):
        # 4 expander bytes per character, plus one set-cursor command per run
        return sum(4 * (1 + len(text)) for _, _, text in runs) * BYTE_SECS

    def _send_runs(self, runs):
        self._lcd.write_runs(runs)
        self._wrote = True
        for x, y, text in runs:
            self._actual[y][x:x + len(text)] = text

    def _flush(self, limit):
        runs = self._pending_runs(limit)
        if not runs:
            return False
        self._send_runs(runs)
        return True

    def _approach(self, boundary):
        """Wait until the wall clock reaches `boundary`. Returns False if this second should be skipped."""
        while True:
            remaining = boundary - time.time()
            if remaining > 2 * GUARD:
                return False  # the wall clock was stepped back; start over
            slack = remaining - SPIN
            if slack <= 0.0005:
                break
            # Sleep half of what's left: wake-ups can be late, so close in with shrinking steps
            time.sleep(slack / 2)
        while True:
            remaining = boundary - time.time()
            if remaining <= 0:
                break
            if remaining > 2 * GUARD:
                return False
        if -remaining > MAX_LATE:
            self._skipped += 1
            return False
        return True

    def _write_clock(self, clock, boundary):
        x0, y, _, width, _ = clock
        text = self._clock_text(clock, boundary)
        have = self._actual[y]
        changed = [x for x in range(x0, min(COLS, x0 + width)) if have[x] != text[x - x0]]
        if not changed:
            self._approach(boundary)
            return

        # Park the cursor on the right-most digit that changes (the seconds), wait, then send it.
        last = changed[-1]
        self._lcd.set_cursor(last, y)
        self._wrote = True
        if not self._approach(boundary):
            return
        self._lcd.write_chars(text[last - x0])
        offset = time.time() - boundary
        have[last] = text[last - x0]

        # Any other digits that changed (tens of seconds, minutes...) follow straight after.
        if len(changed) > 1:
            first = changed[0]
            self._lcd.write(first, y, text[first - x0:last - x0])
            have[first:last] = text[first - x0:last - x0]
        self._record(offset)

    def _record(self, offset):
        self._offsets.append(offset)
        if time.monotonic() - self._stats_start < STATS_SECS:
            return
        xs = sorted(self._offsets)
        n = len(xs)
        log.debug(f"Clock write offset from the second, last {STATS_SECS // 60} min: "
                  f"p50 {xs[n // 2] * 1000:.2f} ms, p99 {xs[min(n - 1, int(n * 0.99))] * 1000:.2f} ms, "
                  f"max {xs[-1] * 1000:.2f} ms ({n} writes, {self._skipped} skipped)")
        self._offsets = []
        self._skipped = 0
        self._stats_start = time.monotonic()
