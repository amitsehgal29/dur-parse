#!/usr/bin/env python3
import io
import json
import os
import tempfile
import unittest

import dur_parse as dp


SAMPLES = os.path.join(os.path.dirname(__file__), "samples")
DURATIONS = os.path.join(SAMPLES, "durations.txt")


def run_main(argv):
    stdout = io.StringIO()
    stderr = io.StringIO()
    old_out, old_err = dp.sys.stdout, dp.sys.stderr
    dp.sys.stdout, dp.sys.stderr = stdout, stderr
    try:
        code = dp.main(argv)
    finally:
        dp.sys.stdout, dp.sys.stderr = old_out, old_err
    err = stderr.getvalue()
    out = stdout.getvalue()
    summary = json.loads(err) if err.strip().startswith("{") else None
    return code, summary, out, err


class ParseTests(unittest.TestCase):
    def test_units_and_compounds(self):
        self.assertEqual(dp.parse_duration("45s"), 45)
        self.assertEqual(dp.parse_duration("1m30s"), 90)
        self.assertEqual(dp.parse_duration("2h15m"), 8100)
        self.assertEqual(dp.parse_duration("1d2h"), 93600)
        self.assertEqual(dp.parse_duration("250ms"), 0.25)
        self.assertEqual(dp.parse_duration("1.5h"), 5400)

    def test_bare_number_is_seconds(self):
        self.assertEqual(dp.parse_duration("90"), 90)
        self.assertEqual(dp.parse_duration("1.5"), 1.5)

    def test_spaces_and_case(self):
        self.assertEqual(dp.parse_duration("1H 2M"), 3720)

    def test_invalid_and_repeated_unit(self):
        with self.assertRaises(ValueError):
            dp.parse_duration("later")
        with self.assertRaises(ValueError):
            dp.parse_duration("1h2h")
        with self.assertRaises(ValueError):
            dp.parse_duration("10x")

    def test_normalized_form(self):
        self.assertEqual(dp.format_hms(90), "1m30s")
        self.assertEqual(dp.format_hms(8100), "2h15m0s")
        self.assertEqual(dp.format_hms(0.25), "0.25s")


class CliTests(unittest.TestCase):
    def test_sample_flags_invalid_line(self):
        code, summary, out, _err = run_main([DURATIONS])
        self.assertEqual(code, 1)
        self.assertFalse(summary["ok"])
        self.assertEqual(summary["lines"], 9)
        self.assertEqual(summary["parsed"], 8)
        self.assertEqual(summary["unparsed"], 1)
        self.assertEqual(summary["total_seconds"], 118125.25)
        self.assertIn("later", out)
        self.assertIn("1d2h", out)
        self.assertIn("0.25", out)

    def test_all_valid_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ok.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("10s\n2m\n")
            code, summary, out, _err = run_main([path])
            self.assertEqual(code, 0)
            self.assertTrue(summary["ok"])
            self.assertEqual(summary["total_seconds"], 130)
            self.assertNotRegex(out, r"\bno\s*$")

    def test_missing_file_exits_two(self):
        code, summary, _out, err = run_main(["/tmp/dur-parse-missing-no-such.txt"])
        self.assertEqual(code, 2)
        self.assertIsNone(summary)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
