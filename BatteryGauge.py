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
"""Battery state of charge from INA237 readings, for several lithium chemistries.

BatteryCurve maps a pack voltage to % remaining using a per-cell resting (open-circuit) voltage
table for the chosen chemistry, scaled by the number of cells in series.

BatteryGauge turns the readings into a stable %:
  - It counts the energy used (V x I, integrated) against the pack's rated Wh. That is smooth and
    accurate over minutes to hours, but drifts if the rated capacity is off.
  - It corrects that count slowly towards the voltage curve, after adding back the voltage the pack
    loses to its internal resistance (I x R, with R measured from load steps). The correction is
    weighted by how steep the curve is: strong at the knees, where voltage says a lot, and weak on
    flat plateaus (LiFePO4 between ~20% and ~90% moves only ~0.1 V per cell, about 1.5% per mV, so
    a few mV of hysteresis or temperature shift would otherwise swing the % by tens of points).
  - The displayed % has hysteresis, so it does not flicker between two values.

Standard library only (no hardware access), so it can be tested anywhere.
"""

import bisect
import csv
import json
import os
import statistics
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

INA237_MAX_VOLTS = 85.0     # the INA237's bus voltage input range
MAX_CELLS = 24


@dataclass(frozen=True)
class Chemistry:
    name: str
    points: tuple               # per-cell ((volts, percent), ...), volts strictly ascending, 0% .. 100%
    cell_nominal: float         # label voltage per cell, for working out cells from a pack's label voltage
    cell_charge_max: float      # full-charge voltage per cell (the pack can sit here just after charging)
    cell_r_mohm: float          # typical internal resistance per cell, used until R has been measured
    common_packs: dict = field(default_factory=dict)  # label voltage -> cells in series


# Resting (open-circuit) voltage per cell. The gauge adds back the I x R sag before looking these up.
# They are typical values; a curve measured on your own pack (tools/battery_curve_from_log.py) is better.
CHEMISTRIES = {
    "LiPo": Chemistry(
        "LiPo",
        ((3.27, 0), (3.61, 5), (3.69, 10), (3.71, 15), (3.73, 20), (3.75, 25), (3.77, 30),
         (3.79, 35), (3.80, 40), (3.82, 45), (3.84, 50), (3.85, 55), (3.87, 60), (3.91, 65),
         (3.95, 70), (3.98, 75), (4.02, 80), (4.08, 85), (4.11, 90), (4.15, 95), (4.20, 100)),
        cell_nominal=3.7, cell_charge_max=4.20, cell_r_mohm=5,
        common_packs={12: 3, 18: 5, 20: 5, 24: 7, 36: 10, 48: 13, 52: 14}),
    "Li-ion": Chemistry(  # NMC cylindrical cells (18650 / 21700): power tool, e-bike and DIY packs
        "Li-ion",
        ((3.00, 0), (3.30, 5), (3.45, 10), (3.56, 20), (3.63, 30), (3.68, 40), (3.74, 50),
         (3.82, 60), (3.90, 70), (3.98, 80), (4.07, 90), (4.18, 100)),
        cell_nominal=3.6, cell_charge_max=4.20, cell_r_mohm=15,
        common_packs={12: 3, 18: 5, 20: 5, 24: 7, 36: 10, 48: 13, 52: 14}),
    "LiFePO4": Chemistry(
        "LiFePO4",
        ((2.50, 0), (3.00, 9), (3.13, 14), (3.20, 17), (3.23, 20), (3.25, 30), (3.28, 40),
         (3.30, 70), (3.33, 90), (3.35, 99), (3.40, 100)),
        cell_nominal=3.2, cell_charge_max=3.65, cell_r_mohm=5,
        common_packs={12: 4, 24: 8, 36: 12, 48: 16}),
}

ALIASES = {
    "lipo": "LiPo", "lipoly": "LiPo",
    "liion": "Li-ion", "nmc": "Li-ion", "18650": "Li-ion", "21700": "Li-ion",
    "lifepo4": "LiFePO4", "lfp": "LiFePO4",
    "custom": "custom",
}

FIXED_R_MOHM = 20   # shunt, wiring, connectors and BMS, added to the cells' own resistance


def chemistry_name(text):
    """The canonical chemistry name for a config value ("lfp" -> "LiFePO4"), or ValueError."""
    key = str(text).strip().lower().replace("-", "").replace("_", "").replace(" ", "")
    if key not in ALIASES:
        raise ValueError(f"Unknown battery chemistry {str(text)!r}")
    return ALIASES[key]


def parse_custom_curve(raw):
    """Validates a config custom_curve: [[volts, percent], ...] from 0% up to 100%."""
    try:
        points = []
        for point in raw:
            if len(point) != 2:
                raise ValueError
            points.append((float(point[0]), float(point[1])))
    except (TypeError, ValueError):
        raise ValueError("custom_curve needs [volts, %] pairs") from None
    if len(points) < 2:
        raise ValueError("custom_curve needs 2+ points")
    for (v1, p1), (v2, p2) in zip(points, points[1:]):
        if v2 <= v1 or p2 < p1:
            raise ValueError("custom_curve must rise in V and %")
    if points[0][1] != 0 or points[-1][1] != 100:
        raise ValueError("custom_curve must go 0% to 100%")
    return tuple(points)


def _cells_from_voltage(chem, volts):
    for label, cells in chem.common_packs.items():
        if abs(volts - label) < 0.05:
            return cells
    cells = round(volts / chem.cell_nominal)
    if cells >= 1 and abs(volts - cells * chem.cell_nominal) <= 0.2:
        return cells
    raise ValueError(f"Can't tell cells from {volts:g} V: set cells")


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{what} must be a number")
    return value


class BatteryCurve:
    """Pack voltage -> % remaining for one chemistry and cell count."""

    def __init__(self, chemistry, cells=0, nominal_voltage=0, custom_curve=()):
        name = chemistry_name(chemistry)
        cells = _number(cells, "cells")
        nominal_voltage = _number(nominal_voltage, "nominal_voltage")
        if cells != int(cells):
            raise ValueError("cells must be a whole number")
        cells = int(cells)

        if name == "custom":
            points = parse_custom_curve(custom_curve)
            chem = Chemistry("custom", points, cell_nominal=points[0][0], cell_charge_max=points[-1][0],
                             cell_r_mohm=10)
            if cells <= 0:
                raise ValueError("custom needs cells set")
        else:
            chem = CHEMISTRIES[name]
            if cells <= 0:
                if nominal_voltage <= 0:
                    raise ValueError("Set cells or nominal_voltage")
                cells = _cells_from_voltage(chem, float(nominal_voltage))

        if not 1 <= cells <= MAX_CELLS:
            raise ValueError(f"cells must be 1-{MAX_CELLS}")
        if cells * chem.cell_charge_max > INA237_MAX_VOLTS:
            raise ValueError(f"{cells} cells is over the INA237's 85 V")

        self.chemistry = chem
        self.cells = cells
        self._volts = [v for v, _ in chem.points]
        self._pcts = [float(p) for _, p in chem.points]

    @property
    def name(self):
        return self.chemistry.name

    @property
    def default_r_ohm(self):
        return (self.cells * self.chemistry.cell_r_mohm + FIXED_R_MOHM) / 1000

    def _segment(self, cell_v):
        """Index i of the segment [i, i+1] that holds cell_v (the end segments beyond the curve)."""
        return min(max(bisect.bisect_right(self._volts, cell_v) - 1, 0), len(self._volts) - 2)

    def soc(self, pack_v):
        """% remaining (float, 0-100) at a resting pack voltage."""
        cell_v = pack_v / self.cells
        if cell_v <= self._volts[0]:
            return 0.0
        if cell_v >= self._volts[-1]:
            return 100.0
        i = self._segment(cell_v)
        v1, v2 = self._volts[i], self._volts[i + 1]
        p1, p2 = self._pcts[i], self._pcts[i + 1]
        return p1 + (p2 - p1) * (cell_v - v1) / (v2 - v1)

    def slope(self, pack_v):
        """How steep the curve is at this voltage, in % per volt per cell."""
        i = self._segment(pack_v / self.cells)
        return (self._pcts[i + 1] - self._pcts[i]) / (self._volts[i + 1] - self._volts[i])

    def cell_voltage(self, soc):
        """The resting voltage per cell at a % remaining (the inverse of soc())."""
        soc = min(max(soc, 0.0), 100.0)
        i = min(max(bisect.bisect_left(self._pcts, soc) - 1, 0), len(self._pcts) - 2)
        p1, p2 = self._pcts[i], self._pcts[i + 1]
        v1, v2 = self._volts[i], self._volts[i + 1]
        return v1 if p2 == p1 else v1 + (v2 - v1) * (soc - p1) / (p2 - p1)

    def in_range(self, pack_v):
        """False for a voltage this pack can't have, i.e. the chemistry or cell count is probably wrong."""
        cell_v = pack_v / self.cells
        return 0.8 * self._volts[0] <= cell_v <= 1.05 * self.chemistry.cell_charge_max

    def describe(self):
        return (f"{self.name} {self.cells}S, "
                f"{self._volts[0] * self.cells:.1f}-{self.chemistry.cell_charge_max * self.cells:.1f} V")


class _Ema:
    """Exponential moving average with time constant tau. Until it has seen enough samples it is a plain
    mean, so it does not stay stuck near the first reading."""

    def __init__(self, tau):
        self.tau = tau
        self.n = 0
        self.value = None

    def update(self, x, dt):
        self.n += 1
        alpha = min(1.0, max(dt / self.tau, 1.0 / self.n))
        self.value = x if self.value is None else self.value + alpha * (x - self.value)
        return self.value


class BatteryGauge:
    """Stable % remaining from (time, bus voltage, current) readings. See the module docstring."""

    TAU_AVG = 30.0          # s, smoothing of V and I for the voltage curve
    TAU_ETA = 300.0         # s, smoothing of the power for the runtime estimate
    TAU_V = 600.0           # s, how fast the energy count is pulled towards the voltage curve
    SLOPE_REF = 150.0       # %/V per cell; flatter than this, the voltage gets full weight
    CATCHUP_V = 0.05        # V per cell the voltage may disagree with the estimate before it catches up fast
    CATCHUP_GAIN = 10.0
    HYSTERESIS = 0.6        # % the estimate must move from the shown value before the display changes
    INIT_POLLS = 5          # readings used for the starting %
    R_STEP_A = 0.1          # a current change at least this big between readings measures R
    R_MAX_OHM = 0.5         # samples beyond +-this are glitches, not resistance
    R_MIN_OHM = 0.005
    R_SAMPLES = 15
    R_MIN_SAMPLES = 3
    RANGE_CHECK_POLLS = 15
    RESTORE_MAX_AGE = 900   # s; a saved state older than this is not used
    RESTORE_MAX_DV = 0.02   # V per cell the voltage may have moved since the state was saved
    MIN_POWER_W = 0.05      # below this the runtime estimate is meaningless (and would divide by zero)

    def __init__(self, curve, capacity_wh, r_mohm=0, log=None):
        capacity_wh = _number(capacity_wh, "capacity")
        r_mohm = _number(r_mohm, "internal_resistance")
        if capacity_wh <= 0:
            raise ValueError("capacity must be > 0 Wh")
        if r_mohm < 0:
            raise ValueError("internal_resistance < 0")
        self.curve = curve
        self.capacity_wh = float(capacity_wh)
        self.r_fixed = r_mohm / 1000 if r_mohm else None
        self.r_prior = curve.default_r_ohm
        self.log = log or (lambda msg: print(msg, flush=True))
        self.lock = threading.Lock()

        self.soc = None         # the estimate, float %
        self.soc_v = None       # what the voltage curve alone says
        self.percent = None     # the displayed %, int
        self.wh_used = 0.0
        self.polls = 0
        self._v_avg = _Ema(self.TAU_AVG)
        self._i_avg = _Ema(self.TAU_AVG)
        self._p_eta = _Ema(self.TAU_ETA)
        self._init = []
        self._prev = None       # (t, v, i, p) of the last reading
        self._r_samples = []
        self._r_logged = None
        self._range_warned = False
        self._pending_state = None

    # --- readings ---

    @property
    def ready(self):
        return self.polls >= self.INIT_POLLS

    @property
    def r_ohm(self):
        if self.r_fixed is not None:
            return self.r_fixed
        if len(self._r_samples) >= self.R_MIN_SAMPLES:
            return max(statistics.median(self._r_samples), self.R_MIN_OHM)
        return self.r_prior

    @property
    def v_avg(self):
        return self._v_avg.value

    @property
    def i_avg(self):
        return self._i_avg.value

    @property
    def p_avg(self):
        return self._p_eta.value

    def _learn_r(self, v, i):
        _, v0, i0, _ = self._prev
        di = i - i0
        if abs(di) < self.R_STEP_A:
            return
        r = -(v - v0) / di
        if abs(r) >= self.R_MAX_OHM:
            return  # keep small negative samples (noise), so the median is not biased upwards
        self._r_samples = (self._r_samples + [r])[-self.R_SAMPLES:]
        if self.r_fixed is None and len(self._r_samples) >= self.R_MIN_SAMPLES:
            r_now = self.r_ohm
            if self._r_logged is None or abs(r_now - self._r_logged) > 0.2 * self._r_logged:
                self._r_logged = r_now
                self.log(f"Battery: measured pack resistance {r_now * 1000:.0f} mOhm "
                         f"({len(self._r_samples)} load steps)")

    def update(self, t, v, i):
        """One reading: t = time.monotonic(), v = bus volts, i = current in amps (positive)."""
        with self.lock:
            p = v * i
            dt = 0.0
            de = 0.0
            if self._prev is not None:
                dt = t - self._prev[0]
                if dt <= 0:
                    return
                de = (self._prev[3] + p) / 2 * dt / 3600   # trapezoid rule, also bridges missed reads
                self.wh_used += de
                self._learn_r(v, i)
            self._prev = (t, v, i, p)
            self.polls += 1
            v_avg = self._v_avg.update(v, dt)
            i_avg = self._i_avg.update(i, dt)
            self._p_eta.update(p, dt)

            if self.polls <= self.INIT_POLLS:
                # Starting %: straight from the (median) voltage, until there are enough readings
                self._init.append((v, i))
                v0 = statistics.median(x for x, _ in self._init) + statistics.median(y for _, y in self._init) * self.r_ohm
                self.soc = self.soc_v = self.curve.soc(v0)
                if self.polls == self.INIT_POLLS and self._pending_state is not None:
                    self._try_restore(v0)
                self.percent = round(self.soc)
                return

            # Energy used since the last reading
            soc = self.soc - de / self.capacity_wh * 100

            # Pull towards the voltage curve, weighted by how much the voltage can tell here
            v_ocv = v_avg + i_avg * self.r_ohm
            soc_v = self.curve.soc(v_ocv)
            slope = self.curve.slope(v_ocv)
            k = dt / self.TAU_V * (1.0 if slope <= self.SLOPE_REF else self.SLOPE_REF / slope)
            if abs(v_ocv / self.curve.cells - self.curve.cell_voltage(soc)) > self.CATCHUP_V:
                k *= self.CATCHUP_GAIN  # far off: wrong start, pack swapped or charging, capacity way off
            soc += min(k, 1.0) * (soc_v - soc)

            self.soc = min(max(soc, 0.0), 100.0)
            self.soc_v = soc_v
            if abs(self.soc - self.percent) >= self.HYSTERESIS:
                self.percent = round(self.soc)

            if not self._range_warned and self.polls >= self.RANGE_CHECK_POLLS and not self.curve.in_range(v_avg):
                self._range_warned = True
                self.log(f"Battery: {v_avg:.2f} V is outside the {self.curve.describe()} range; "
                         f"check Battery.chemistry and Battery.cells")

    def eta(self):
        """Runtime remaining as "H:MM", ">10H", or "-:--" when there is no meaningful load."""
        with self.lock:
            power = self._p_eta.value
            if self.soc is None or power is None or power < self.MIN_POWER_W:
                return "-:--"
            hours = self.soc / 100 * self.capacity_wh / power
        if hours >= 10:
            return ">10H"
        h = int(hours)
        return f"{h:1d}:{int((hours - h) * 60):02d}"

    # --- saved state, so a restart part way through a race keeps the estimate ---

    def to_state(self, now_wall=None):
        with self.lock:
            if not self.ready:
                return None
            return {
                "time": time.time() if now_wall is None else now_wall,
                "chemistry": self.curve.name,
                "cells": self.curve.cells,
                "soc": self.soc,
                "wh_used": self.wh_used,
                "r_ohm": self.r_ohm,
                "v_cell": (self.v_avg + self.i_avg * self.r_ohm) / self.curve.cells,
            }

    def restore(self, state, age_s):
        """Offer a saved state. It is checked against the voltage once the first readings are in."""
        with self.lock:
            self._pending_state = (state, age_s)

    def _try_restore(self, v0):
        state, age_s = self._pending_state
        self._pending_state = None
        try:
            reason = None
            if state["chemistry"] != self.curve.name or state["cells"] != self.curve.cells:
                reason = "battery settings changed"
            elif not 0 <= age_s <= self.RESTORE_MAX_AGE:
                reason = f"saved {age_s / 60:.0f} min ago"
            else:
                dv = v0 / self.curve.cells - state["v_cell"]
                if abs(dv) > self.RESTORE_MAX_DV:
                    reason = f"voltage moved {dv * 1000:+.0f} mV/cell"
            if reason:
                self.log(f"Battery: not using the saved estimate ({reason}); starting from the voltage")
                return
            self.soc = min(max(float(state["soc"]), 0.0), 100.0)
            self.wh_used += float(state["wh_used"])
            if 0 < state["r_ohm"] < self.R_MAX_OHM:
                self.r_prior = float(state["r_ohm"])
            self.log(f"Battery: restored {self.soc:.1f}% from {age_s:.0f} s ago "
                     f"(voltage alone says {self.soc_v:.1f}%)")
        except (KeyError, TypeError, ValueError) as ex:
            self.log(f"Battery: saved estimate unreadable ({ex!r})")

    # --- calibration log ---

    LOG_FIELDS = ["iso_time", "uptime_s", "cells", "v_avg", "i_avg", "p_avg", "wh_used", "soc", "soc_v", "r_mohm"]

    def log_row(self, uptime_s):
        with self.lock:
            return [datetime.now().isoformat(timespec="seconds"), f"{uptime_s:.0f}", self.curve.cells,
                    f"{self.v_avg:.4f}", f"{self.i_avg:.4f}", f"{self.p_avg:.3f}", f"{self.wh_used:.4f}",
                    f"{self.soc:.2f}", f"{self.soc_v:.2f}", f"{self.r_ohm * 1000:.1f}"]


def save_state(path, state):
    """Atomically writes the gauge state (fsync'd: the next thing may be a power cut)."""
    path = Path(path).expanduser()
    tmp_path = path.with_name(path.name + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as file:
        json.dump(state, file)
        file.flush()
        os.fsync(file.fileno())
    os.replace(tmp_path, path)


def load_state(path):
    """The saved gauge state, or None."""
    try:
        with open(Path(path).expanduser(), encoding="utf-8") as file:
            state = json.load(file)
        return state if isinstance(state, dict) else None
    except (OSError, ValueError):
        return None


def append_log(path, gauge, uptime_s):
    """Appends one row to the calibration CSV, with a header if the file is new.
    Each row is fsync'd, because a run-down test ends with the power being cut."""
    path = Path(path).expanduser()
    new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if new:
            writer.writerow(BatteryGauge.LOG_FIELDS)
        writer.writerow(gauge.log_row(uptime_s))
        file.flush()
        os.fsync(file.fileno())
