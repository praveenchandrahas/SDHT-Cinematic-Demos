import unittest
import numpy as np

from sound.spatial import VBAPPanner, load_profile, slerp_direction


class SpatialPannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = load_profile()
        cls.panner = VBAPPanner(cls.profile)
        speakers = {s["name"]: s for s in cls.profile["speakers"]}
        cls.vectors = {
            name: np.asarray(speakers[name]["direction"], dtype=np.float64)
            for name in cls.panner.names
        }

    def test_exact_speaker_direction_is_localised(self):
        for index, name in enumerate(self.panner.names):
            gains = self.panner.pan(self.vectors[name])
            self.assertAlmostEqual(gains[index], 1.0, places=8)
            self.assertEqual(np.count_nonzero(gains), 1)

    def test_pan_gains_are_nonnegative_and_power_normalised(self):
        paths = [
            ("TFL", "TFR"),
            ("SL", "SR"),
            ("FL", "FR"),
            ("C", "TFL"),
            ("SL", "FL"),
            ("TFL", "C"),
        ]
        for start, end in paths:
            for amount in np.linspace(0.0, 1.0, 31):
                direction = slerp_direction(
                    self.vectors[start], self.vectors[end], amount
                )
                gains = self.panner.pan(direction)
                self.assertEqual(gains.shape, (7,))
                self.assertGreaterEqual(float(np.min(gains)), 0.0)
                self.assertAlmostEqual(float(np.linalg.norm(gains)), 1.0, places=7)
                self.assertLessEqual(np.count_nonzero(gains), 3)

    def test_panned_vector_points_in_requested_direction(self):
        for start, end in [("TFL", "TFR"), ("SL", "SR"), ("C", "TFL")]:
            direction = slerp_direction(
                self.vectors[start], self.vectors[end], 0.43
            )
            gains = self.panner.pan(direction)
            reconstructed = gains @ self.panner.vectors
            reconstructed /= np.linalg.norm(reconstructed)
            self.assertGreater(float(np.dot(reconstructed, direction)), 0.99999)

    def test_lfe_is_not_a_vbap_direction(self):
        self.assertNotIn("LFE", self.panner.names)


if __name__ == "__main__":
    unittest.main()
