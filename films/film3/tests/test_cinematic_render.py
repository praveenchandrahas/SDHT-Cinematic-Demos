import unittest
import numpy as np

from visual.cinematic_render import Scene


class CinematicRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = Scene(640, 360)

    def test_ray_cast_builds_a_finite_terrain(self):
        self.assertGreater(float(self.scene.hit.mean()), 0.40)
        self.assertTrue(np.isfinite(self.scene.hm).all())
        self.assertTrue(np.isfinite(self.scene.surface).all())

    def test_all_story_phases_render_as_rgb_frames(self):
        for t in (0.2, 3.5, 6.7, 7.5, 9.5, 12.0, 14.5):
            frame = self.scene.render(t)
            self.assertEqual(frame.shape, (360, 640, 3))
            self.assertEqual(frame.dtype, np.uint8)
            self.assertTrue(np.isfinite(frame).all())

    def test_the_travelling_front_changes_the_same_terrain(self):
        before = self.scene.render(6.7).astype(np.int16)
        crossing = self.scene.render(9.5).astype(np.int16)
        self.assertGreater(float(np.mean(np.abs(crossing - before))), 1.0)

    def test_final_contraction_reduces_the_visible_field(self):
        wide = self.scene.render(13.5)
        contracted = self.scene.render(14.9)
        wide_visible = int(np.count_nonzero(np.max(wide, axis=2) > 12))
        final_visible = int(np.count_nonzero(np.max(contracted, axis=2) > 12))
        self.assertLess(final_visible, wide_visible)


if __name__ == "__main__":
    unittest.main()
