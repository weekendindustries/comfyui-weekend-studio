"""Running one job: {jobId, workflowId, version, values, images} → progress → output images.

The order is the security story, so it is fixed:
  1. the workflow must be published here, at the version the app's form was drawn from
  2. every value passes validate_values (types, ranges, dropdown options AS OF NOW)
  3. input images are fetched, sniffed (PNG/JPEG/WebP only), size-capped, and saved under
     ComfyUI's input folder in a folder of this job's own
  4. only then is the stored graph filled and queued on this ComfyUI

Transport-agnostic: the relay (round 2) and the signed-out direct server (round 6) both hand this
a job plus three callables — fetch an input's bytes, put an output's bytes, emit an event.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import struct

from .description import validate_values
from .graph import GraphError, fill_graph
from .store import StoreError

MAX_INPUT_BYTES = 40 * 1024 * 1024
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
INPUT_SUBFOLDER = "weekend-studio"


class RunError(Exception):
    """A run that can't go ahead, with a code the app can turn into a sentence.
    not-found · stale · missing-nodes · invalid · bad-image · comfy · canceled · no-output · busy"""

    def __init__(self, code: str, message: str, details=None):
        super().__init__(message)
        self.code = code
        self.details = details


def sniff_image(data: bytes):
    """The extension for PNG/JPEG/WebP bytes, else None. By content, never by a name we were told."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def strip_metadata(data: bytes) -> bytes:
    """The picture without its text metadata (0.2.2). Save Image and Preview Image write the whole
    workflow into the PNG (a "prompt" and a "workflow" text chunk); some savers put it in WebP/JPEG
    EXIF. These bytes leave the computer, and the workflow is the person's own — so it's cut out,
    by rewriting the file's chunks: the pixels aren't decoded or re-encoded, nothing is lost.
    Bytes that don't parse are returned as they are (a browser couldn't show them either)."""
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return _strip_png(data)
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return _strip_webp(data)
        if data[:3] == b"\xff\xd8\xff":
            return _strip_jpeg(data)
    except (IndexError, ValueError, struct.error):
        pass
    return data


PNG_TEXT = {b"tEXt", b"zTXt", b"iTXt", b"eXIf"}


def _strip_png(data: bytes) -> bytes:
    out, i = [data[:8]], 8
    while i < len(data):
        (length,) = struct.unpack(">I", data[i:i + 4])
        kind = data[i + 4:i + 8]
        end = i + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG")
        if kind not in PNG_TEXT:
            out.append(data[i:end])
        i = end
        if kind == b"IEND":
            break
    return b"".join(out)


def _strip_webp(data: bytes) -> bytes:
    out, i = [], 12
    while i + 8 <= len(data):
        kind = data[i:i + 4]
        (size,) = struct.unpack("<I", data[i + 4:i + 8])
        if i + 8 + size > len(data):
            raise ValueError("truncated WebP")
        end = i + 8 + size + (size & 1)        # chunks are padded to an even length
        chunk = data[i:end]
        if kind == b"VP8X":
            chunk = chunk[:8] + bytes([chunk[8] & ~0x0C]) + chunk[9:]   # no EXIF (0x08) or XMP (0x04) any more
        if kind not in (b"EXIF", b"XMP "):
            out.append(chunk)
        i = end
    body = b"".join(out)
    return b"RIFF" + struct.pack("<I", len(body) + 4) + b"WEBP" + body


def _strip_jpeg(data: bytes) -> bytes:
    out, i = [data[:2]], 2
    while i < len(data):
        if data[i] != 0xFF:
            raise ValueError("not a JPEG marker")
        marker = data[i + 1]
        if marker == 0xDA:              # start of scan: the rest is pixels
            out.append(data[i:])
            break
        if 0xD0 <= marker <= 0xD9 or marker == 0x01:
            out.append(data[i:i + 2])
            i += 2
            continue
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        seg = data[i:i + 2 + length]
        # APP1 = EXIF/XMP, COM = comment; APP0 (JFIF), APP2 (ICC color) and APP14 (Adobe) stay.
        if marker not in (0xE1, 0xFE):
            out.append(seg)
        i += 2 + length
    return b"".join(out)


GLB_MIME = "model/gltf-binary"


def is_glb(data: bytes) -> bool:
    """A binary glTF, by its header: magic 'glTF', version 2, and a JSON chunk first."""
    return len(data) >= 20 and data[:4] == b"glTF" and struct.unpack("<I", data[4:8])[0] == 2 and data[16:20] == b"JSON"


def strip_glb_metadata(data: bytes) -> bytes:
    """The model without the workflow ComfyUI writes into it (0.6.0). Save 3D Model puts the whole prompt and
    workflow into the glTF's `asset.extras`, as Save Image does into a PNG; these bytes leave the computer and the
    workflow is the person's own, so it's cut out. Only the JSON chunk is rewritten: the binary chunk (the mesh,
    its textures) is copied as it is. Bytes that don't parse are returned as they are."""
    try:
        (total,) = struct.unpack("<I", data[8:12])
        (json_len,) = struct.unpack("<I", data[12:16])
        doc = json.loads(data[20:20 + json_len].decode("utf-8"))
        if not isinstance(doc, dict):
            return data
        asset = doc.get("asset")
        changed = False
        if isinstance(asset, dict) and "extras" in asset:
            del asset["extras"]
            changed = True
        if "extras" in doc:
            del doc["extras"]
            changed = True
        if not changed:
            return data
        body = json.dumps(doc, separators=(",", ":")).encode("utf-8")
        body += b" " * ((4 - len(body) % 4) % 4)   # chunks are 4-byte aligned; JSON pads with spaces
        rest = data[20 + json_len:min(total, len(data))]
        out = struct.pack("<I", len(body)) + b"JSON" + body + rest
        return b"glTF" + struct.pack("<II", 2, 12 + len(out)) + out
    except (IndexError, ValueError, struct.error, UnicodeDecodeError):
        return data


def mime_for(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    return {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "application/octet-stream")


class Runner:
    def __init__(self, store, client, input_dir: str, object_info=None):
        """
        store       WorkflowStore
        client      the ComfyUI client (comfy_client.ComfyClient, or a fake in tests):
                      object_info(), run(graph) async-iterates events, outputs(prompt_id),
                      view(image) -> bytes, cancel(prompt_id)
        input_dir   ComfyUI's input folder (folder_paths.get_input_directory())
        """
        self.store = store
        self.client = client
        self.input_dir = input_dir
        self._prompts = {}      # job id → ComfyUI prompt id, while running
        self._canceled = set()

    async def run(self, job: dict, *, fetch_input, put_output, emit) -> dict:
        job_id = job.get("jobId")
        if not isinstance(job_id, str) or not JOB_ID_RE.match(job_id):
            raise RunError("invalid", "bad job id")
        if job_id in self._prompts:
            raise RunError("busy", "this job is already running")
        self._prompts[job_id] = None
        job_dir = os.path.join(self.input_dir, INPUT_SUBFOLDER, job_id)
        try:
            return await self._run(job, job_id, job_dir, fetch_input, put_output, emit)
        finally:
            self._prompts.pop(job_id, None)
            self._canceled.discard(job_id)
            shutil.rmtree(job_dir, ignore_errors=True)

    async def _run(self, job, job_id, job_dir, fetch_input, put_output, emit):
        # 1. Published, at this version.
        try:
            rec = self.store.get(str(job.get("workflowId", "")))
        except StoreError as e:
            raise RunError("not-found", "this workflow isn't published on this machine any more") from e
        object_info = await self.client.object_info()
        desc = self.store.describe(rec, object_info)
        if job.get("version") != desc["version"]:
            raise RunError("stale", "this workflow changed in ComfyUI — reopen it to see its new settings")
        if desc.get("missing"):
            raise RunError("missing-nodes", "this workflow needs nodes that aren't installed", desc["missing"])
        if not desc["outputs"]:
            raise RunError("no-output", "this workflow has no Weekend Output, Save Image or Preview Image node")

        # 2. Every value, against the description as it is now.
        images = job.get("images") or []
        if not isinstance(images, list) or not all(isinstance(k, str) for k in images):
            raise RunError("invalid", "bad image list")
        checked = validate_values(desc, job.get("values"), images)
        if not checked["ok"]:
            raise RunError("invalid", "some settings aren't valid", checked["errors"])
        self._check_canceled(job_id)

        # 3. Input pixels: fetched, sniffed, capped, saved in this job's own folder.
        refs = {}
        if images:
            os.makedirs(job_dir, exist_ok=True)
        for i, key in enumerate(images):
            data = await fetch_input(key)
            if not isinstance(data, (bytes, bytearray)) or not data:
                raise RunError("bad-image", "an input image didn't arrive", [key])
            if len(data) > MAX_INPUT_BYTES:
                raise RunError("bad-image", "an input image is larger than 40 MB", [key])
            ext = sniff_image(bytes(data[:16]))
            if not ext:
                raise RunError("bad-image", "an input image isn't a PNG, JPEG or WebP", [key])
            name = f"in{i}.{ext}"
            with open(os.path.join(job_dir, name), "wb") as f:
                f.write(data)
            # LoadImage and the bridge nodes take a path relative to the input folder. (LoadImage
            # has VALIDATE_INPUTS, so ComfyUI skips its dropdown check for this value.)
            refs[key] = f"{INPUT_SUBFOLDER}/{job_id}/{name}"
        self._check_canceled(job_id)

        # 4. Fill and queue.
        try:
            graph = fill_graph(rec["graph"], desc, checked["values"], refs, object_info)
        except GraphError as e:
            raise RunError("stale", f"the saved workflow doesn't match its settings ({e})") from e

        prompt_id = None
        finished = False
        ended = False     # ComfyUI itself said the prompt is over (done, error or interrupted)
        try:
            # aclosing: leaving early closes the run's ComfyUI socket now, not whenever it's collected.
            async with contextlib.aclosing(self.client.run(graph)) as events:
                async for ev in events:
                    t = ev.get("type")
                    if t == "queued":
                        prompt_id = ev["prompt_id"]
                        self._prompts[job_id] = prompt_id
                        if job_id in self._canceled:
                            await self.client.cancel(prompt_id)
                        await emit({"type": "queued", "position": ev.get("position")})
                    elif t == "progress":
                        await emit({"type": "progress", "value": ev.get("value"), "max": ev.get("max"), "node": ev.get("node")})
                    elif t == "executing":
                        await emit({"type": "executing", "node": ev.get("node")})
                    elif t == "error":
                        ended = True
                        raise RunError("comfy", ev.get("message") or "ComfyUI stopped with an error",
                                       {"node": ev.get("node"), "nodeType": ev.get("node_type")})
                    elif t == "interrupted":
                        ended = True
                        raise RunError("canceled", "canceled")
                    elif t == "done":
                        finished = ended = True
                        break
        finally:
            # Abandoned while queued or running — the browser tab closed (its next progress write
            # failed), the relay dropped, a task cancel: take the prompt out of ComfyUI too. Otherwise
            # it runs later on inputs this run's cleanup has already deleted, and fails at LoadImage.
            if prompt_id is not None and not ended:
                await self.client.cancel(prompt_id)
        if not finished or prompt_id is None:
            raise RunError("comfy", "lost touch with ComfyUI before the run finished")

        # 5. Outputs, in the description's order. A picture saver reports `images`, a 3D saver `3d` (0.6.0).
        history = await self.client.outputs(prompt_id)
        count = 0
        not_glb = False
        for out in desc["outputs"]:
            model = out.get("kind") == "model"
            for saved in (history.get(out["node"]) or {}).get("3d" if model else "images") or []:
                if not isinstance(saved, dict):
                    continue
                data = await self.client.view(saved)
                if not data or len(data) > MAX_OUTPUT_BYTES:
                    continue
                if model:
                    # GLB only, by its bytes: an OBJ or FBX a 3D saver wrote is left here, and said so below.
                    if not is_glb(data):
                        not_glb = True
                        continue
                    await put_output(count, strip_glb_metadata(data), GLB_MIME)
                else:
                    await put_output(count, strip_metadata(data), mime_for(saved.get("filename", "")))
                count += 1
        if not count:
            if not_glb:
                raise RunError("no-output", "the workflow saved a 3D file that isn't a GLB: save it as .glb")
            raise RunError("no-output", "the workflow finished without an image")
        await emit({"type": "done", "outputs": count})
        return {"outputs": count, "promptId": prompt_id}

    async def cancel(self, job_id: str) -> bool:
        """Cancel a job: before it's queued it never starts; queued or running, ComfyUI drops it."""
        if job_id not in self._prompts:
            return False
        self._canceled.add(job_id)
        prompt_id = self._prompts.get(job_id)
        if prompt_id:
            await self.client.cancel(prompt_id)
        return True

    def _check_canceled(self, job_id):
        if job_id in self._canceled:
            raise RunError("canceled", "canceled")

