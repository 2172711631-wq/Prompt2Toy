"""Run offline regression tests for recipes, offsets, size and loose shells."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
from build import audit, build, write_model

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def recipe(name):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf-8"))


class TestModels(unittest.TestCase):
    def test_variants(self):
        for name in ("cocoa", "nap"):
            for mode in ("figure", "keycap"):
                with (
                    self.subTest(name=name, mode=mode),
                    tempfile.TemporaryDirectory() as d,
                ):
                    data = recipe(name)
                    model, labels, _ = build(data, mode, 40, 0)
                    report = audit(model, mode, 0)
                    if mode == "figure":
                        self.assertAlmostEqual(report["size_mm"][2], 40, places=5)
                    else:
                        self.assertGreater(min(report["envelope_gap_xy_mm"]), 0)
                    write_model(Path(d), model, labels, data["palette"], 512, report)
                    self.assertEqual(report["shells"], 1)
                    with zipfile.ZipFile(Path(d) / "print.zip") as z:
                        self.assertEqual(
                            set(z.namelist()), {"model.obj", "model.mtl", "color.png"}
                        )
                        self.assertIsNone(z.testzip())
                        self.assertIn(b"usemtl paint", z.read("model.obj"))
                        self.assertIn(b"map_Kd color.png", z.read("model.mtl"))

    def test_bore_changes_only_locally(self):
        volumes = []
        for delta in (-0.05, 0, 0.05):
            solid, _, _ = build(recipe("mx-blank"), "keycap", 45, delta)
            report = audit(solid, "keycap", delta)
            self.assertLess(report["cross_max_section_error_mm2"], 0.0001)
            self.assertTrue(np.allclose(report["size_mm"], [18.34, 18.38, 6.9]))
            volumes.append(solid.volume())
        self.assertTrue(volumes[0] > volumes[1] > volumes[2])

    def test_loose_part_rejected(self):
        data = recipe("nap")
        data["parts"].append(["ball", "milk", [0, 0, 25], [1, 1, 1]])
        with self.assertRaisesRegex(ValueError, "shells"):
            build(data, "figure", 45, 0)


if __name__ == "__main__":
    unittest.main()
