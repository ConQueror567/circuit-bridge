import contextlib
import csv
import io
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from assembly import inventory
from project import evaluate, read, verify


class ProjectChecks(unittest.TestCase):
    def test_measurements_match_units_and_bounds(self):
        checks = {"out": {"unit": "V", "min": 2.4, "max": 2.6}}
        for value, expected in ((2.4, "pass"), (2.51, "pass"), (2.6, "pass"), (2.8, "fail")):
            self.assertEqual(evaluate(checks, {"out": {"unit": "V", "value": value}})[0]["status"], expected)
        for bad in (math.nan, math.inf, None, True):
            with self.assertRaises(ValueError):
                evaluate(checks, {"out": {"unit": "V", "value": bad}})
        with self.assertRaises(ValueError):
            evaluate(checks, {"out": {"unit": "mV", "value": 2.5}})

    def test_exclusions_and_design_export(self):
        asm = {"top":"board", "blocks":{"board":[{"ref":"U", "block":"cell", "count":2}],
                                       "cell":[{"ref":"R1", "part":"res"},
                                               {"ref":"J1", "part":"connector", "fit":"dnp"},
                                               {"ref":"V1", "part":"source", "fit":"test_fixture"}]},
               "catalog":{key:{"value":key} for key in ("res","connector","source")}}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            inventory(asm, folder)
            actual = folder / "design.csv"
            shutil.copyfile(folder/"instances.csv", actual)
            summary = inventory(asm, folder, actual)
            self.assertEqual((summary["to_buy"], summary["coverage"], summary["unresolved"]),
                             (2, "reconciled", ["res"]))
            with actual.open("a", encoding="utf-8") as out:
                out.write("J4,extra,plug,install\n")
            self.assertEqual(inventory(asm, folder, actual)["coverage"], "mismatch")
            with (folder / "parts-to-buy.csv").open(encoding="utf-8-sig") as src:
                row, = csv.DictReader(src)
            self.assertEqual(row["references"], "U1/R1 U2/R1")
            asm["blocks"]["cell"].append({"ref":"X1","block":"board"})
            with self.assertRaisesRegex(ValueError,"Recursive"):
                inventory(asm, folder)

    def test_blocked_run_and_frozen_contract(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            shutil.copytree(ROOT/"examples/divider-bank", root/"input")
            spec_path = root/"input/project.json"
            args = SimpleNamespace(spec=spec_path, output=root/"runs", baseline=None,
                                   matlab=str(root/"missing-executable"), timeout=1)
            self.assertEqual(verify(args), 1)
            first, = args.output.iterdir()
            self.assertEqual(read(first/"report.json")["cases"][0]["status"], "incomplete")
            args.baseline = first
            spec = read(spec_path)
            spec["cases"][0]["checks"]["nominal_low"]["min"] = 0
            spec_path.write_text(json.dumps(spec))
            self.assertEqual(verify(args), 1)
            second, = set(args.output.iterdir()) - {first}
            self.assertIn("changed since the baseline", read(second/"report.json")["error"])


if __name__ == "__main__":
    unittest.main()
