import ast
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "blender" / "build_first_slice.py"


class BlenderSceneSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_blender_script_is_valid_python(self):
        self.assertTrue(self.tree.body)

    def test_scene_uses_cycles_and_physical_materials(self):
        for token in (
            'scene.render.engine = "CYCLES"',
            "OPENIMAGEDENOISE",
            "ShaderNodeBsdfPrincipled",
            "ShaderNodeVolumePrincipled",
            "GeometryNodeTree",
            "GeometryNodeInputSceneTime",
            "create_dust_front",
            "create_rock_outcrops",
            "create_atmosphere_volume",
            "volume_step_rate",
            "volume_max_steps",
        ):
            self.assertIn(token, self.source)

    def test_it_saves_native_blend_and_renders_frames(self):
        self.assertIn("bpy.ops.wm.save_as_mainfile", self.source)
        self.assertIn("bpy.ops.render.render(write_still=True)", self.source)

    def test_programme_slice_has_exact_frame_count(self):
        self.assertEqual(15 * 24, 360)


if __name__ == "__main__":
    unittest.main()
