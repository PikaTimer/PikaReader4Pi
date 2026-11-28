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
"""Builds a Battery.custom_curve (and the pack's real usable capacity) from a run-down log.

1. Set Battery.log_file in ~/.PikaReader4Pi.cfg (somewhere on the SD card, not /tmp).
2. Charge the pack fully, then run the unit as you would at a race until it shuts off.
3. Run:  python3 tools/battery_curve_from_log.py <log_file> [--cells N] [--r MOHM]
4. Paste the printed settings into the [Battery] table of ~/.PikaReader4Pi.cfg.

The log can hold several runs; the last one is used unless --run says otherwise.
"""

import argparse
import csv
import statistics
import sys

TARGETS = [0, 2, 4, 6, 8, 10] + list(range(15, 101, 5))


def split_runs(rows):
    """A new run starts wherever wh_used goes down (the gauge started again from zero)."""
    runs, current, last = [], [], None
    for row in rows:
        if last is not None and row["wh_used"] < last - 1e-6:
            runs.append(current)
            current = []
        current.append(row)
        last = row["wh_used"]
    if current:
        runs.append(current)
    return runs


def rolling_median(values, window):
    half = window // 2
    return [statistics.median(values[max(0, i - half):i + half + 1]) for i in range(len(values))]


def pool_adjacent_violators(values):
    """The closest non-decreasing sequence (least squares) to values."""
    blocks = []  # [sum, count]
    for v in values:
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s, n = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += n
    out = []
    for s, n in blocks:
        out.extend([s / n] * n)
    return out


def interp(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    if xs[hi] == xs[lo]:
        return ys[lo]
    return ys[lo] + (ys[hi] - ys[lo]) * (x - xs[lo]) / (xs[hi] - xs[lo])


def build_curve(run, cells, r_ohm, window=11):
    """[(cell volts, %), ...] at TARGETS, and the run's usable energy in Wh."""
    energy = run[-1]["wh_used"]
    if energy <= 0:
        raise ValueError("no energy used in this run")
    # Resting voltage per cell, smoothed over ~10 minutes (one row per minute)
    cell_v = rolling_median([(r["v_avg"] + r["i_avg"] * r_ohm) / cells for r in run], window)
    remaining = [100 * (1 - r["wh_used"] / energy) for r in run]

    # Ascending in %, with voltage forced to rise with %
    pairs = sorted(zip(remaining, cell_v))
    pcts = [p for p, _ in pairs]
    volts = pool_adjacent_violators([v for _, v in pairs])

    curve = []
    for target in TARGETS:
        v = interp(target, pcts, volts)
        if curve and v < curve[-1][0] + 0.001:
            v = curve[-1][0] + 0.001  # custom_curve volts must be strictly ascending
        curve.append((round(v, 3), target))
    return curve, energy


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log", help="the CSV written by Battery.log_file")
    parser.add_argument("--cells", type=int, help="cells in series (default: from the log)")
    parser.add_argument("--r", type=float, metavar="MOHM", help="pack resistance in mOhm (default: from the log)")
    parser.add_argument("--run", type=int, default=-1, help="which run in the log to use (0 = first, -1 = last)")
    args = parser.parse_args(argv)

    with open(args.log, newline="", encoding="utf-8") as file:
        rows = []
        for raw in csv.DictReader(file):
            try:
                rows.append({k: float(raw[k]) for k in ("uptime_s", "cells", "v_avg", "i_avg", "wh_used", "r_mohm")})
            except (KeyError, TypeError, ValueError):
                continue  # a header repeated by a new file, or a row cut short by the power going off

    runs = [run for run in split_runs(rows) if len(run) >= 2]
    if not runs:
        sys.exit("No usable rows in the log.")
    try:
        run = runs[args.run]
    except IndexError:
        sys.exit(f"The log has {len(runs)} run(s).")

    cells = args.cells or int(run[-1]["cells"])
    r_mohm = args.r if args.r is not None else statistics.median(r["r_mohm"] for r in run)
    curve, energy = build_curve(run, cells, r_mohm / 1000)
    hours = (run[-1]["uptime_s"] - run[0]["uptime_s"]) / 3600

    print(f"# {len(runs)} run(s) in {args.log}; using one of {len(run)} rows ({hours:.1f} h logged, "
          f"{energy:.1f} Wh used, {cells} cells, R = {r_mohm:.0f} mOhm)")
    if run[0]["wh_used"] > 0.02 * energy:
        print(f"# Note: {run[0]['wh_used']:.1f} Wh had already been used at the first row")
    print("# For an accurate curve the run must start fully charged and end when the unit shuts off.")
    print("# Paste into the [Battery] table of ~/.PikaReader4Pi.cfg:")
    print(f"capacity = {energy:.1f}")
    print('chemistry = "custom"')
    print(f"cells = {cells}")
    print("custom_curve = [" + ", ".join(f"[{v:.3f}, {p}]" for v, p in curve) + "]")


if __name__ == "__main__":
    main()
