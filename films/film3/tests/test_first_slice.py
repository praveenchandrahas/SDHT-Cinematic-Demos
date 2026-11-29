import unittest

import numpy as np

from timeline import FILE_CHANNEL_ORDER, SAMPLE_RATE
from sound.first_slice import DURATION_S, build_audio
from visual.first_slice import FRAME_COUNT, HEIGHT, WIDTH, render_frame


class FirstSliceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audio = build_audio()

    def test_audio_has_correct_duration_and_channel_count(self):
        self.assertEqual(self.audio.shape, (int(DURATION_S * SAMPLE_RATE), 8))
        self.assertEqual(len(FILE_CHANNEL_ORDER), 8)
        self.assertEqual(self.audio.shape[0], 720_000)

    def test_audio_is_finite_and_below_safety_ceiling(self):
        self.assertTrue(np.all(np.isfinite(self.audio)))
        self.assertLessEqual(float(np.max(np.abs(self.audio))), 0.2)

    def test_lfe_is_separate_and_has_no_subsonic_stunt(self):
        lfe_index = FILE_CHANNEL_ORDER.index("LFE")
        lfe = self.audio[:, lfe_index]
        self.assertGreater(float(np.max(np.abs(lfe))), 0.005)
        self.assertLessEqual(float(np.max(np.abs(lfe))), 0.02)

    def test_video_frames_render_at_expected_size(self):
        self.assertEqual(FRAME_COUNT, 360)
        # Include the exact start of the travelling front, when its particle
        # field lies completely outside the frame, as well as its late edge.
        for frame in (0, 120, 168, 170, 240, 331, 348):
            image = render_frame(frame)
            self.assertEqual(image.size, (WIDTH, HEIGHT))
            self.assertEqual(image.mode, "RGB")


if __name__ == "__main__":
    unittest.main()
