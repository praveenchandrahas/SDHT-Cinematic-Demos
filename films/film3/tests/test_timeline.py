import unittest

import timeline as T


class TimelineTests(unittest.TestCase):
    def test_timeline_is_consistent(self):
        self.assertEqual(T.validate_timeline(), [])

    def test_programme_duration(self):
        self.assertEqual(T.DURATION_S, 150.0)
        self.assertEqual(T.frame_at(T.DURATION_S), 3600)
        self.assertEqual(T.sample_at(T.DURATION_S), 7_200_000)

    def test_frame_and_sample_clocks_agree(self):
        samples_per_frame = T.SAMPLE_RATE // T.FPS
        for seconds in (0.0, 5.0, 12.0, 32.0, 78.0, 102.0, 146.0, 150.0):
            self.assertEqual(T.sample_at(seconds), T.frame_at(seconds) * samples_per_frame)

    def test_sequence_boundaries_are_contiguous(self):
        self.assertEqual(T.SEQUENCES[0]["start"], 0.0)
        self.assertEqual(T.SEQUENCES[-1]["end"], T.DURATION_S)
        for left, right in zip(T.SEQUENCES, T.SEQUENCES[1:]):
            self.assertEqual(left["end"], right["start"])

    def test_channel_orders_are_explicit_and_distinct(self):
        self.assertEqual(T.CHANNEL_COUNT, 8)
        self.assertEqual(len(T.FILE_CHANNEL_ORDER), 8)
        self.assertEqual(len(T.VBAP_CHANNEL_ORDER), 7)
        self.assertNotIn("LFE", T.VBAP_CHANNEL_ORDER)
        self.assertNotEqual(T.FILE_CHANNEL_ORDER, T.VBAP_CHANNEL_ORDER)

    def test_time_bounds(self):
        with self.assertRaises(ValueError):
            T.frame_at(-0.01)
        with self.assertRaises(ValueError):
            T.sample_at(T.DURATION_S + 0.01)
        with self.assertRaises(TypeError):
            T.frame_at("5")


if __name__ == "__main__":
    unittest.main()
