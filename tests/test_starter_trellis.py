"""The bundled TRELLIS.2 Prompt or Picture to 3D starter (0.6.0): a 3D-only workflow that 3D's genAi lists.

Checked on the file as shipped, without ComfyUI: its wires are whole, it ends in ONE Save 3D Model (so the
node's output is the textured model, never a preview), the picture is an optional reference, and every
setting it shows points at a real widget. Loaded, validated and published in ComfyUI 0.44 on 2026-12-12
(the only validation errors were the model files that test install doesn't have)."""
import json
import os
import unittest

from weekend_studio.description import MODEL_NODES

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "..", "example_workflows", "TRELLIS.2 Prompt or Picture to 3D.json")


class TrellisStarter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PATH, encoding="utf-8") as f:
            cls.wf = json.load(f)
        cls.nodes = {n["id"]: n for n in cls.wf["nodes"]}

    def test_wires_are_whole(self):
        for link_id, src, src_slot, dst, dst_slot, _typ in self.wf["links"]:
            self.assertIn(link_id, self.nodes[src]["outputs"][src_slot]["links"])
            self.assertEqual(self.nodes[dst]["inputs"][dst_slot]["link"], link_id)

    def test_one_model_save_and_no_preview(self):
        savers = [n for n in self.wf["nodes"] if n["type"] in MODEL_NODES]
        self.assertEqual([n["type"] for n in savers], ["SaveGLB"])
        self.assertFalse([n for n in self.wf["nodes"] if n["type"] in ("PreviewImage", "SaveImage", "WeekendOutput")])

    def test_picture_is_an_optional_reference_that_skips_the_picture_step(self):
        ins = [n for n in self.wf["nodes"] if n["type"] == "WeekendImageIn"]
        self.assertEqual(len(ins), 1)
        self.assertEqual(ins[0]["widgets_values"][0], "reference")
        # its `provided` output drives the switch: picture sent → use it, else Flux makes one
        provided = ins[0]["outputs"][2]["links"]
        switch = next(n for n in self.wf["nodes"] if n["type"] == "ComfySwitchNode")
        self.assertIn(next(i for i in switch["inputs"] if i["name"] == "switch")["link"], provided)

    def test_marks_point_at_real_settings(self):
        ws = self.wf["extra"]["weekendStudio"]
        self.assertEqual(ws["name"], "TRELLIS.2 Prompt or Picture to 3D")
        labels = [m["label"] for m in ws["marks"]]
        self.assertEqual(labels, ["Prompt", "Picture seed", "Shape seed", "Detail", "Faces", "Texture size"])
        for m in ws["marks"]:
            node = self.nodes[int(m["node"])]
            self.assertTrue(any(i["name"] == m["input"] and i.get("widget") and i["link"] is None
                                for i in node["inputs"]), m)
        prompt = ws["marks"][0]
        self.assertEqual(prompt.get("role"), "prompt")


if __name__ == "__main__":
    unittest.main()
