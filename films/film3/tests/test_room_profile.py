import json
import math
import unittest
from pathlib import Path


PROFILE_PATH = Path(__file__).resolve().parents[1] / "rig" / "reference-room-profile.json"


class RoomProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))

    def test_profile_is_explicitly_reference_only(self):
        self.assertEqual(self.profile["status"], "reference_only_not_live_mix_approved")

    def test_seven_directional_speakers_and_one_lfe(self):
        speakers = self.profile["speakers"]
        directional = [s for s in speakers if s["direction"] is not None]
        self.assertEqual(len(directional), 7)
        self.assertEqual(sum(s["role"] == "subwoofer" for s in speakers), 1)
        for speaker in directional:
            norm = math.sqrt(sum(v * v for v in speaker["direction"]))
            self.assertAlmostEqual(norm, 1.0, delta=0.002, msg=speaker["name"])

    def test_vbap_and_file_orders_are_explicit(self):
        orders = self.profile["audio_orders"]
        self.assertEqual(
            orders["vbap_direction_order"],
            ["FL", "FR", "TFL", "TFR", "C", "SL", "SR"],
        )
        self.assertEqual(
            orders["film2_encoded_file_order"],
            ["FL", "FR", "C", "LFE", "TFL", "TFR", "SL", "SR"],
        )
        self.assertNotEqual(
            orders["spatial_engine_bus_order"],
            orders["film2_encoded_file_order"],
        )

    def test_height_speakers_use_physical_rl_rr_ports(self):
        speakers = {s["name"]: s for s in self.profile["speakers"]}
        self.assertEqual(speakers["TFL"]["physical_output_port"], 2)
        self.assertEqual(speakers["TFL"]["physical_port_suffix"], "RL")
        self.assertEqual(speakers["TFR"]["physical_output_port"], 3)
        self.assertEqual(speakers["TFR"]["physical_port_suffix"], "RR")

    def test_expected_file_to_port_map_is_one_to_one(self):
        mapping = self.profile["audio_orders"]["expected_file_channel_to_physical_port"]
        self.assertEqual(len(mapping), 8)
        indices = [m["interface_port_index"] for m in mapping]
        self.assertEqual(sorted(indices), list(range(8)))
        self.assertEqual(
            {m["file_channel"] for m in mapping},
            {"FL", "FR", "C", "LFE", "TFL", "TFR", "SL", "SR"},
        )

    def test_unverified_conditions_are_not_hidden(self):
        cautions = " ".join(self.profile["cautions"]).lower()
        self.assertIn("not yet been confirmed", cautions)
        self.assertIn("provisional", cautions)
        self.assertIn("plan-view", cautions)


if __name__ == "__main__":
    unittest.main()
