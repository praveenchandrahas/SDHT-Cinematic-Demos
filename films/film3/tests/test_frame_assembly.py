import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.assemble_frame_chunks import assemble_frames


class FrameChunkAssemblyTests(unittest.TestCase):
    def _make_frame(self, path, size=(16, 9)):
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, (12, 20, 28)).save(path)

    def test_assembles_sorted_contiguous_frame_chunks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            chunks, out = root / "chunks", root / "assembled"
            for frame in (1, 2):
                self._make_frame(chunks / "chunk-a" / f"frame_{frame:04d}.png")
            for frame in (3, 4):
                self._make_frame(chunks / "chunk-b" / f"frame_{frame:04d}.png")
            scene = root / "scene.blend"
            scene.write_bytes(b"blender-scene-placeholder")
            result = assemble_frames(chunks, out, frame_count=4, scene_path=scene)
            self.assertTrue(result["frames_verified"])
            self.assertEqual(result["frame_count"], 4)
            self.assertEqual(result["resolution"], [16, 9])
            self.assertTrue((out / "frame_0001.png").exists())
            self.assertTrue((out / "frame_0004.png").exists())
            self.assertTrue((out / "scene.blend").exists())

    def test_missing_frames_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self._make_frame(root / "chunks" / "frame_0001.png")
            with self.assertRaisesRegex(ValueError, "missing"):
                assemble_frames(root / "chunks", root / "out", frame_count=2)

    def test_duplicate_frame_numbers_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self._make_frame(root / "chunks" / "a" / "frame_0001.png")
            self._make_frame(root / "chunks" / "b" / "frame_0001.png")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                assemble_frames(root / "chunks", root / "out", frame_count=1)


if __name__ == "__main__":
    unittest.main()
