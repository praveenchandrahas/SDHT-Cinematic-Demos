"""Checks on the score that do not need any rendering."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import score as S  # noqa: E402


class ScoreTest(unittest.TestCase):
    def test_movements_tile_the_film(self):
        spans = sorted(S.MOVEMENTS.values())
        self.assertEqual(spans[0][0], 0.0)
        for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
            self.assertAlmostEqual(a1, b0)
        self.assertLessEqual(spans[-1][1], S.DUR)

    def test_no_voice_in_silence_or_overlapping(self):
        caps = sorted(S.CAPTIONS)
        for a, b in zip(caps, caps[1:]):
            self.assertLessEqual(a[1], b[0], "voice lines overlap: %r %r" % (a[3], b[3]))
        for t0, t1, *_ in caps:
            for s0, s1 in S.SILENCE:
                self.assertTrue(t1 <= s0 or t0 >= s1, "voice line inside digital silence at %.1f s" % t0)

    def test_bass_stays_in_the_clean_bands(self):
        hum = S.BELL_PARTIALS[0][0]
        self.assertTrue(47 <= hum <= 57)
        self.assertTrue(47 <= S.STRING_F[0] <= 57)

    def test_events_inside_their_movements(self):
        line, shape = S.MOVEMENTS["line"], S.MOVEMENTS["shape"]
        self.assertTrue(all(line[0] <= e["t"] < line[1] for e in S.PLUCKS))
        self.assertTrue(all(shape[0] <= f["t"] < shape[1] for f in S.FIGURES))
        colour = S.MOVEMENTS["colour"]
        self.assertTrue(all(colour[0] <= d["t"] < colour[1] for d in S.DROPS))
        self.assertTrue(all(colour[0] <= s["t"] and s["t"] + s["d"] <= S.RISE[0] for s in S.STROKES))

    def test_the_strike_follows_silence(self):
        self.assertTrue(any(abs(s1 - S.STRIKE) < 1e-6 for _, s1 in S.SILENCE))

    def test_one_speaker_per_figure_and_ink(self):
        self.assertEqual(len({f["spk"] for f in S.FIGURES}), len(S.FIGURES))
        self.assertEqual(len({i[2] for i in S.INKS}), len(S.INKS))


if __name__ == "__main__":
    unittest.main()
