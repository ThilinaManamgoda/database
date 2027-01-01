"""Offline check of the "Small 1080p" profiles. Run: python3 -m unittest scripts/test_small_profiles.py"""
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
APPS = {"TV": "sonarr", "Movie": "radarr"}


def load(folder, name):
    return yaml.safe_load((ROOT / folder / f"{name}.yml").read_text(encoding="utf-8"))


def scores(kind):
    profile = load("profiles", f"Small 1080p - {kind}")
    return {f["name"]: f["score"] for f in profile[f"custom_formats_{APPS[kind]}"]}


def bounds(name):
    size, = load("custom_formats", f"Small 1080p - {name}")["conditions"]
    return float(size["minSize"]), float(size["maxSize"])


class SmallProfiles(unittest.TestCase):
    def test_references_exist(self):
        for kind in APPS:
            for name in scores(kind):
                for condition in load("custom_formats", name)["conditions"]:
                    if "pattern" in condition:
                        load("regex_patterns", condition["pattern"])

    def test_profile_settings(self):
        for kind in APPS:
            profile = load("profiles", f"Small 1080p - {kind}")
            self.assertIs(profile["upgradesAllowed"], False)
            self.assertEqual(profile["minCustomFormatScore"], 0)
            self.assertEqual(profile["language"], "any")

    def test_quality_order(self):
        for kind in APPS:
            order = [
                {q["id"] for q in entry["qualities"]} if "qualities" in entry else entry["id"]
                for entry in load("profiles", f"Small 1080p - {kind}")["qualities"]
            ]
            self.assertEqual(order, [{9, 11, 10}, 12, {14, 15, 13}])

    def test_bands_do_not_overlap(self):
        # The apps exclude the minimum and include the maximum, so shared edges are fine.
        self.assertEqual([bounds("TV Small"), bounds("TV Medium")], [(0.3, 2), (2, 4)])
        self.assertEqual(
            [bounds("Movie Small"), bounds("Movie Medium"), bounds("Movie Oversized")],
            [(1, 3), (3, 7), (15, 1000)],
        )

    def test_codec_never_outranks_size(self):
        for kind in APPS:
            s = scores(kind)
            medium = s[f"Small 1080p - {kind} Medium"]
            self.assertGreater(s["x265"], 0)
            self.assertLess(medium + s["x265"] + s["h265"], s[f"Small 1080p - {kind} Small"])

    def test_audio_rule_ignores_unknown(self):
        conditions = load("custom_formats", "Small 1080p - Wrong Audio")["conditions"]
        self.assertEqual([c["language"] for c in conditions], ["original", "english", "unknown"])
        for c in conditions:
            self.assertEqual(
                (c["type"], c["required"], c["negate"], c["exceptLanguage"]),
                ("language", True, True, False),
            )
        for kind in APPS:
            self.assertEqual(scores(kind)["Small 1080p - Wrong Audio"], -999999)


if __name__ == "__main__":
    unittest.main()
