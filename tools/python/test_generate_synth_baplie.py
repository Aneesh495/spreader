#!/usr/bin/env python3
"""
Spreader: Container Terminal Operating System
Unit Test Suite for Synthetic BAPLIE Generator
"""

from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from generate_synth_baplie import compute_iso_check_digit, generate_synthetic_baplie


class TestGenerateSynthBaplie(unittest.TestCase):

    def test_iso_check_digit_calculation(self):
        self.assertEqual(compute_iso_check_digit("CSQU", 305438), 3)
        self.assertEqual(compute_iso_check_digit("MSKU", 12345), 9)

    def test_baplie_generation_22(self):
        edi = generate_synthetic_baplie(container_count=25, baplie_version="2.2")

        self.assertTrue(edi.startswith("UNA:+.? '"))
        self.assertIn("UNH+1+BAPLIE:D:95B:UN:SMDG22'", edi)
        self.assertIn("BGM+BAY+0125E+9'", edi)
        self.assertIn("TDT+20+0125E+1", edi)
        self.assertIn("LOC+5+CNSHA:139:6'", edi)
        self.assertIn("UNT+", edi)
        self.assertIn("UNZ+1+000101'", edi)

        # Count EQD segments
        eqd_count = edi.count("EQD+CN+")
        self.assertEqual(eqd_count, 25)

    def test_container_capacity_boundaries(self):
        for count in (-1, 337):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "0 and 336"):
                generate_synthetic_baplie(container_count=count)

        for count in (0, 336):
            with self.subTest(count=count):
                edi = generate_synthetic_baplie(container_count=count)
                slots = [line for line in edi.splitlines() if line.startswith("LOC+147+")]
                self.assertEqual(len(slots), count)
                self.assertEqual(len(set(slots)), count)

    def test_generation_preserves_caller_random_stream(self):
        original_state = random.getstate()
        try:
            random.seed(123)
            state = random.getstate()
            first = generate_synthetic_baplie(container_count=10, seed=17)
            self.assertEqual(random.getstate(), state)
            second = generate_synthetic_baplie(container_count=10, seed=17)
            self.assertEqual(first, second)
            self.assertNotEqual(first, generate_synthetic_baplie(container_count=10, seed=18))
        finally:
            random.setstate(original_state)

    def test_stdout_is_identical_to_the_saved_edi_fixture(self):
        script = Path(__file__).with_name("generate_synth_baplie.py")
        args = [sys.executable, str(script), "--count", "3"]
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "fixture.edi"
            subprocess.run(args + ["--output", str(destination)], check=True, capture_output=True)
            piped = subprocess.run(args, check=True, capture_output=True).stdout
            self.assertEqual(piped, destination.read_bytes())
            self.assertTrue(piped.endswith(b"UNZ+1+000101'\n"))

    def test_baplie_generation_31(self):
        edi = generate_synthetic_baplie(container_count=10, baplie_version="3.1")
        self.assertIn("UNH+1+BAPLIE:D:D00B:UN:SMDG31'", edi)
        eqd_count = edi.count("EQD+CN+")
        self.assertEqual(eqd_count, 10)


    def test_output_error_is_reported_without_traceback(self):
        script = Path(__file__).with_name("generate_synth_baplie.py")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "untouched").write_text("keep me", encoding="utf-8")
            result = subprocess.run([sys.executable, str(script), "--count", "1",
                                     "--output", str(path)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn(f"could not write BAPLIE output to {str(path)!r}", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual((path / "untouched").read_text(encoding="utf-8"), "keep me")


if __name__ == "__main__":
    unittest.main()
