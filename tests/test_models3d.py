"""3D models back from ComfyUI (0.6.0, 2026-12-12: 3D's genAi tool).

A workflow that ends in Save 3D Model (SaveGLB), Save 3D (Advanced) or Preview 3D (Advanced) sends back a GLB
(output kind "model") instead of a picture; its embedded workflow is cut out first, as Save Image's is.
"""
import copy
import json
import os
import struct
import tempfile
import unittest

from weekend_studio.description import build_description, output_problems, outputs_of, validate_description
from weekend_studio.runner import GLB_MIME, RunError, Runner, is_glb, strip_glb_metadata
from weekend_studio.store import WorkflowStore
from tests.helpers import fx

OBJECT_INFO = copy.deepcopy(fx("object_info.json"))
# What ComfyUI 0.44 lists for its 3D savers (comfy_extras/nodes_save_3d.py, nodes_load_3d.py), trimmed.
OBJECT_INFO.update({
    "ImageToMesh": {"input": {"required": {"image": ["IMAGE"], "steps": ["INT", {"default": 12, "min": 1, "max": 100}]}},
                    "output": ["MESH"], "output_name": ["mesh"], "name": "ImageToMesh", "output_node": False},
    "SaveGLB": {"input": {"required": {"mesh": ["MESH"], "filename_prefix": ["STRING", {"default": "3d/ComfyUI"}]}},
                "output": [], "output_name": [], "name": "SaveGLB", "display_name": "Save 3D Model", "output_node": True},
    "Preview3DAdvanced": {"input": {"required": {"model_3d": ["FILE_3D"], "width": ["INT", {"default": 1024}], "height": ["INT", {"default": 1024}]}},
                          "output": [], "output_name": [], "name": "Preview3DAdvanced", "output_node": True},
})


def picture_to_3d():
    """Load Image → a mesh maker → Save 3D Model, with a Preview Image of the picture on the way."""
    return {
        "10": {"class_type": "LoadImage", "_meta": {"title": "Load Image"}, "inputs": {"image": "chair.png"}},
        "11": {"class_type": "ImageToMesh", "_meta": {"title": "Image to Mesh"}, "inputs": {"image": ["10", 0], "steps": 12}},
        "12": {"class_type": "SaveGLB", "_meta": {"title": "Save 3D Model"}, "inputs": {"mesh": ["11", 0], "filename_prefix": "3d/ComfyUI"}},
        "13": {"class_type": "PreviewImage", "_meta": {"title": "Preview Image"}, "inputs": {"images": ["10", 0]}},
    }


def glb(doc, binary=b"\x01\x02\x03\x04"):
    body = json.dumps(doc).encode()
    body += b" " * ((4 - len(body) % 4) % 4)
    chunks = struct.pack("<I", len(body)) + b"JSON" + body + struct.pack("<I", len(binary)) + b"BIN\x00" + binary
    return b"glTF" + struct.pack("<II", 2, 12 + len(chunks)) + chunks


class Outputs(unittest.TestCase):
    def test_a_saved_model_is_the_result_not_the_preview_picture(self):
        self.assertEqual(outputs_of(picture_to_3d()), [{"node": "12", "kind": "model"}])

    def test_preview_3d_only_when_nothing_saves(self):
        g = picture_to_3d()
        g["12"] = {"class_type": "Preview3DAdvanced", "inputs": {"model_3d": ["11", 0], "width": 1024, "height": 1024}}
        self.assertEqual(outputs_of(g), [{"node": "12", "kind": "model"}])

    def test_an_unwired_3d_saver_says_so_and_pictures_are_used(self):
        g = picture_to_3d()
        g["12"]["inputs"].pop("mesh")
        self.assertEqual(outputs_of(g), [{"node": "13", "kind": "image"}])
        self.assertTrue(any("Save 3D Model isn't connected" in p and "3D model" in p for p in output_problems(g)))

    def test_the_description_is_valid_and_takes_the_picture(self):
        d = build_description("w3d", "Chair to 3D", picture_to_3d(), OBJECT_INFO)
        self.assertEqual(d["outputs"], [{"node": "12", "kind": "model"}])
        self.assertTrue(validate_description(d)["ok"], validate_description(d))
        self.assertIn("image", [i["type"] for i in d["inputs"]])

    def test_an_unknown_output_kind_is_still_refused(self):
        d = build_description("w3d", "Chair to 3D", picture_to_3d(), OBJECT_INFO)
        d["outputs"][0]["kind"] = "video"
        self.assertFalse(validate_description(d)["ok"])


class GlbBytes(unittest.TestCase):
    def test_the_workflow_inside_the_model_goes_and_the_mesh_stays(self):
        src = glb({"asset": {"version": "2.0", "extras": {"prompt": "{secret}", "workflow": "{nodes}"}}, "extras": {"x": 1}, "meshes": []},
                  binary=b"MESHDATA")
        out = strip_glb_metadata(src)
        self.assertTrue(is_glb(out))
        (total,) = struct.unpack("<I", out[8:12])
        self.assertEqual(total, len(out), "the header's length is the file's")
        (jlen,) = struct.unpack("<I", out[12:16])
        self.assertEqual(jlen % 4, 0, "the JSON chunk stays 4-byte aligned")
        doc = json.loads(out[20:20 + jlen])
        self.assertEqual(doc["asset"], {"version": "2.0"})
        self.assertNotIn("extras", doc)
        self.assertNotIn(b"secret", out)
        self.assertTrue(out.endswith(b"BIN\x00MESHDATA"), "the binary chunk is copied as it is")

    def test_a_clean_model_and_bytes_that_dont_parse_pass_through(self):
        clean = glb({"asset": {"version": "2.0"}})
        self.assertIs(strip_glb_metadata(clean), clean)
        bad = b"glTF" + b"\x02\0\0\0" + b"\xff" * 12
        self.assertEqual(strip_glb_metadata(bad), bad)

    def test_only_glb_counts(self):
        self.assertFalse(is_glb(b"o cube\nv 0 0 0\n"))
        self.assertFalse(is_glb(b"\x89PNG\r\n\x1a\n" + b"\0" * 32))


class FakeComfy3D:
    def __init__(self, data, history=None):
        self.data = data
        self.history = history or {"12": {"3d": [{"filename": "ComfyUI_00001_.glb", "subfolder": "3d", "type": "output"}]},
                                   "13": {"images": [{"filename": "p.png", "subfolder": "", "type": "temp"}]}}
        self.viewed = []

    async def object_info(self, fresh=False):
        return OBJECT_INFO

    async def run(self, graph):
        yield {"type": "queued", "prompt_id": "p1", "position": 0}
        yield {"type": "done"}

    async def outputs(self, prompt_id):
        return self.history

    async def view(self, saved):
        self.viewed.append(saved)
        return self.data

    async def cancel(self, prompt_id):
        pass


class RunAModel(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.input_dir = os.path.join(self.tmp.name, "input")
        os.makedirs(self.input_dir)
        self.store = WorkflowStore(os.path.join(self.tmp.name, "store"))
        self.rec = self.store.publish("Chair to 3D", picture_to_3d())
        self.version = self.store.describe(self.rec, OBJECT_INFO)["version"]
        self.outputs = []

    def tearDown(self):
        self.tmp.cleanup()

    async def go(self, client):
        async def fetch_input(key):
            return b"\x89PNG\r\n\x1a\n" + b"\0" * 32

        async def put_output(i, data, mime):
            self.outputs.append((i, data, mime))

        async def emit(ev):
            pass

        job = {"jobId": "job3d", "workflowId": self.rec["id"], "version": self.version, "values": {}, "images": ["10.image"]}
        return await Runner(self.store, client, self.input_dir).run(job, fetch_input=fetch_input, put_output=put_output, emit=emit)

    async def test_the_glb_comes_back_without_its_workflow(self):
        client = FakeComfy3D(glb({"asset": {"version": "2.0", "extras": {"prompt": "{secret}"}}}))
        res = await self.go(client)
        self.assertEqual(res["outputs"], 1)
        (i, data, mime) = self.outputs[0]
        self.assertEqual((i, mime), (0, GLB_MIME))
        self.assertTrue(is_glb(data))
        self.assertNotIn(b"secret", data)
        self.assertEqual(client.viewed, [{"filename": "ComfyUI_00001_.glb", "subfolder": "3d", "type": "output"}],
                         "the model only: the preview picture isn't sent")

    async def test_a_3d_file_that_isnt_a_glb_is_said_plainly(self):
        with self.assertRaises(RunError) as cm:
            await self.go(FakeComfy3D(b"o cube\nv 0 0 0\n"))
        self.assertEqual(cm.exception.code, "no-output")
        self.assertIn("isn't a GLB", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
