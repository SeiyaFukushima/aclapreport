#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Seiya Fukushima
# SPDX-License-Identifier: BSD-3-Clause

import os
import subprocess
import sys
import unittest

COMMAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aclapreport")

ZONES = ("Core", "Middle", "Outer")
WHEELS = ("FL", "FR", "RL", "RR")
CHANNELS = (
    ["time", "Lap Number", "Lap Time", "Ground Speed", "Throttle Pos",
     "Brake Pos", "Fuel Level", "Last Sector Time"]
    + [f"Tire Temp {z} {w}" for z in ZONES for w in WHEELS]
)

# A small recording that has the same structure as a Telemetrick CSV.
#   lap 0: out lap (the recording starts in the middle of the lap)
#   lap 1-3: complete laps (100.000 s, 99.000 s and 101.000 s)
#   lap 4: not finished
# "Last Sector Time" is reported after the lap number has advanced, so the
# last sector of a lap is the first event of the next lap.
# (lap number, "Lap Time" of the first sample, speeds, throttles, brakes,
#  first fuel level, mean tyre temperatures (core, middle, outer),
#  changes of "Last Sector Time")
LAPS = [
    (0, 50.0, [50, 60, 70, 80], [100, 100, 100, 100], [0, 0, 0, 0], 32.0,
     (20, 20, 20), [0.0, 70.0, 40.0]),
    (1, 0.033, [100, 200, 150, 120], [100, 50, 0, 50], [0, 0, 10, 20], 30.0,
     (70, 60, 50), [20.0, 30.0, 40.0]),
    (2, 0.033, [110, 210, 150, 130], [100, 60, 20, 60], [0, 10, 10, 10], 28.0,
     (75, 64, 54), [30.0, 29.5, 40.5]),
    (3, 0.033, [105, 205, 155, 125], [100, 40, 20, 0], [0, 0, 0, 20], 25.8,
     (80, 68, 58), [29.0, 31.0, 39.0]),
    (4, 0.033, [100, 110], [100, 100], [0, 0], 23.5,
     (82, 70, 60), [31.0, 29.0]),
]
LAP_TIMES = "60.000,100.000,99.000,101.000"


def make_csv(lap_times=LAP_TIMES, channels=CHANNELS, eol="\r\n", bad_cell=None):
    """Build the text of a Telemetrick CSV."""
    lines = [
        "Format,AC pyTelemetry CSV",
        "Venue,Test Track",
        f'lapTimes,"{lap_times}"',
        "Laps,5",
        "",
        "",
        ",".join(channels),
        ",".join(["s"] + ["unit"] * (len(channels) - 1)),
    ]
    time = 0.0
    sector = 0.0
    for no, first, speeds, throttles, brakes, fuel, tyres, events in LAPS:
        for k in range(len(speeds)):
            if k < len(events):
                sector = events[k]
            row = {
                "time": f"{time}",
                "Lap Number": f"{no}",
                "Lap Time": f"{first + 25 * k}",
                "Ground Speed": f"{speeds[k]}",
                "Throttle Pos": f"{throttles[k]}",
                "Brake Pos": f"{brakes[k]}",
                "Last Sector Time": f"{sector}",
            }
            if k == 0:
                row["Fuel Level"] = f"{fuel}"
            if k in (1, 3):
                for zone, mean in zip(ZONES, tyres):
                    for wheel, diff in zip(WHEELS, (-2, 2, -2, 2)):
                        row[f"Tire Temp {zone} {wheel}"] = f"{mean + diff}"
            if bad_cell and (no, k) == bad_cell[0]:
                row[bad_cell[1]] = "abc"
            lines.append(",".join(row.get(c, "") for c in channels))
            time += 0.5
    return eol.join(lines) + eol


def run(text, *args):
    result = subprocess.run(
        [sys.executable, COMMAND, *args],
        input=text.encode("utf-8"),
        capture_output=True,
    )
    result.out = result.stdout.decode("utf-8")
    result.err = result.stderr.decode("utf-8")
    return result


def tsv_rows(result):
    return [line.split("\t") for line in result.out.splitlines()]


class TestReport(unittest.TestCase):

    def test_tsv_rows(self):
        result = run(make_csv(), "--tsv")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.err, "")
        self.assertEqual(tsv_rows(result), [
            ["1", "100.000", "200.0", "100.0", "50.0", "50.0", "2.000",
             "70.0", "60.0", "50.0", "30.000", "40.000", "30.000",
             "0.500", "1.000", "1.000"],
            ["2", "99.000", "210.0", "110.0", "60.0", "75.0", "2.200",
             "75.0", "64.0", "54.0", "29.500", "40.500", "29.000",
             "0.000", "1.500", "0.000"],
            ["3", "101.000", "205.0", "105.0", "40.0", "25.0", "2.300",
             "80.0", "68.0", "58.0", "31.000", "39.000", "31.000",
             "1.500", "0.000", "2.000"],
        ])

    def test_sectors_add_up_to_lap_time(self):
        for row in tsv_rows(run(make_csv(), "--tsv")):
            self.assertAlmostEqual(
                float(row[10]) + float(row[11]) + float(row[12]),
                float(row[1]), places=3)

    def test_vertical_table_is_the_default(self):
        result = run(make_csv())
        self.assertEqual(result.returncode, 0)
        table = [line.split() for line in result.out.splitlines()]
        self.assertEqual(len(table), 16)
        self.assertEqual(table[0], ["lap", "1", "2", "3"])
        self.assertEqual(table[1], ["lap_time", "100.000", "99.000", "101.000"])
        self.assertEqual(table[13], ["sector1_delta", "0.500", "0.000", "1.500"])
        self.assertEqual(table[15], ["sector3_delta", "1.000", "0.000", "2.000"])

    def test_unfinished_lap_is_not_used_for_the_best_sector(self):
        # sector 1 of lap 4 (29.000) is faster than any complete lap
        rows = tsv_rows(run(make_csv(), "--tsv"))
        self.assertEqual(rows[1][13], "0.000")

    def test_brake_threshold(self):
        rows = tsv_rows(run(make_csv(), "--tsv", "--brake-threshold", "15"))
        self.assertEqual([row[5] for row in rows], ["25.0", "0.0", "25.0"])

    def test_header_of_tsv(self):
        rows = tsv_rows(run(make_csv(), "--tsv", "--header"))
        self.assertEqual(rows[0], [
            "lap", "lap_time", "speed_max", "speed_min", "throttle_avg",
            "brake_pct", "fuel_used", "tyre_core", "tyre_middle", "tyre_outer",
            "sector1", "sector2", "sector3",
            "sector1_delta", "sector2_delta", "sector3_delta"])
        self.assertEqual([row[0] for row in rows[1:]], ["1", "2", "3"])

    def test_lap_whose_sectors_do_not_add_up_is_skipped(self):
        result = run(make_csv(lap_times="60.000,100.000,98.000,101.000"), "--tsv")
        self.assertEqual(result.returncode, 0)
        self.assertEqual([row[0] for row in tsv_rows(result)], ["1", "3"])
        self.assertIn("lap 2 skipped", result.err)

    def test_lf_and_crlf_give_the_same_result(self):
        crlf = run(make_csv(eol="\r\n"), "--tsv")
        lf = run(make_csv(eol="\n"), "--tsv")
        self.assertEqual(crlf.returncode, 0)
        self.assertEqual(crlf.out, lf.out)


class TestErrors(unittest.TestCase):

    def assert_error(self, result, message=""):
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.out, "")
        self.assertIn(message, result.err)

    def test_empty_input(self):
        self.assert_error(run(""), "channel header not found")

    def test_not_a_telemetrick_csv(self):
        self.assert_error(run("\x00\x01\x02\nabc,def\n"))

    def test_missing_channel(self):
        channels = [c for c in CHANNELS if c != "Ground Speed"]
        result = run(make_csv(channels=channels))
        self.assert_error(result, "channel not found: Ground Speed")

    def test_value_is_not_a_number(self):
        result = run(make_csv(bad_cell=((1, 1), "Ground Speed")))
        self.assert_error(result, "invalid input data")

    def test_lap_times_are_not_numbers(self):
        result = run(make_csv(lap_times="60.000,abc"))
        self.assert_error(result, "invalid input data")

    def test_no_complete_lap(self):
        result = run(make_csv(lap_times="60.000"))
        self.assert_error(result, "no complete laps found")

    def test_brake_threshold_out_of_range(self):
        result = run(make_csv(), "--brake-threshold", "150")
        self.assert_error(result, "--brake-threshold")

    def test_header_needs_tsv(self):
        result = run(make_csv(), "--header")
        self.assert_error(result, "--tsv")


if __name__ == "__main__":
    unittest.main()
