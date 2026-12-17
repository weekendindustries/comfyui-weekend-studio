"""Every starter in example_workflows/ (2026-12-16: the owner's seven from his ComfyUI joined Flux3 Klein Edit
and TRELLIS.2). Checked on the files as shipped, without ComfyUI: wires are whole, each ends in exactly one
thing Weekend Studio takes back (Weekend Output for a picture, one Save 3D Model for 3D), every setting it
shows points at a real widget, and nothing in it names a folder on the computer it was made on."""
import json
import os
import re
import unittest

from weekend_studio.description import MODEL_NODES

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "..", "example_workflows")

PICTURE = {
    "Flux3 Klein Edit": 3,
    "Ideogram 4.6": 3,
    "MiniMax H3 Image": 3,
    "MOSS-Image": 3,
    "Qwen Image 2.1": 3,
    "Z-Image Turbo": 0,
}
MODEL = {
    "TRELLIS.2 Prompt or Picture to 3D",
    "Pixal3D Prompt or Picture to 3D",
    "Hunyuan3D 2.1 Prompt or Picture to 3D (shape)",
}
LOCAL_PATH = re.compile(r"[A-Za-z]:\\\\|/Users/|/home/|\\\\Users\\\\")


def load(name):
    with open(os.path.join(FOLDER, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


class Starters(unittest.TestCase):
    def test_folder_holds_exactly_the_known_starters(self):
        names = sorted(f[:-5] for f in os.listdir(FOLDER) if f.endswith(".json"))
        self.assertEqual(names, sorted(set(PICTURE) | MODEL))

    def test_readme_explains_every_starter(self):
        with open(os.path.join(HERE, "..", "README.md"), encoding="utf-8") as f:
            readme = f.read()
        for name in set(PICTURE) | MODEL:
            self.assertIn(f"**{name}**", readme, name)

    def test_each_starter(self):
        for name in sorted(set(PICTURE) | MODEL):
            with self.subTest(name):
                wf = load(name)
                nodes = {n["id"]: n for n in wf["nodes"]}

                for link_id, src, src_slot, dst, dst_slot, _typ in wf["links"]:
                    self.assertIn(link_id, nodes[src]["outputs"][src_slot]["links"])
                    self.assertEqual(nodes[dst]["inputs"][dst_slot]["link"], link_id)

                ws = wf["extra"]["weekendStudio"]
                self.assertEqual(ws["name"], name)
                self.assertIsNone(ws.get("id"))  # the node gives it an id when it's published
                self.assertEqual(ws["marks"][0]["label"], "Prompt")
                for m in ws["marks"]:
                    node = nodes[int(m["node"])]
                    self.assertTrue(any(i["name"] == m["input"] and i.get("widget") and i["link"] is None
                                        for i in node["inputs"]), m)

                self.assertIsNone(LOCAL_PATH.search(json.dumps(wf)))

                types = [n["type"] for n in wf["nodes"]]
                self.assertFalse({"PreviewImage", "SaveImage"} & set(types))
                ins = [n for n in wf["nodes"] if n["type"] == "WeekendImageIn"]
                if name in MODEL:
                    self.assertEqual([t for t in types if t in MODEL_NODES], ["SaveGLB"])
                    self.assertNotIn("WeekendOutput", types)
                    self.assertEqual([n["widgets_values"][0] for n in ins], ["reference"])
                else:
                    self.assertEqual(types.count("WeekendOutput"), 1)
                    self.assertFalse([t for t in types if t in MODEL_NODES])
                    kinds = [n["widgets_values"][0] for n in ins]
                    self.assertEqual(kinds.count("area"), 1)
                    self.assertEqual(kinds.count("reference"), PICTURE[name])

    def test_steps_never_roll_like_a_seed(self):
        # 0.6.1: a Steps primitive left on "randomize" rolled 1–30 every run (Z-Image Turbo, 12-14).
        for name in sorted(set(PICTURE) | MODEL):
            wf = load(name)
            nodes = {n["id"]: n for n in wf["nodes"]}
            for m in wf["extra"]["weekendStudio"]["marks"]:
                node = nodes[int(m["node"])]
                vals = node.get("widgets_values")
                if "seed" in m["label"].lower() or not node["type"].startswith("Primitive"):
                    continue
                with self.subTest(name, label=m["label"]):
                    self.assertNotIn("randomize", vals if isinstance(vals, list) else [])


if __name__ == "__main__":
    unittest.main()
