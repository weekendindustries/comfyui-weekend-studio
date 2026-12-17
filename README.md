# Weekend Studio for ComfyUI

Use your own ComfyUI workflows as generators in Weekend Studio.

1. Install **Weekend Studio** from ComfyUI Manager and restart ComfyUI.
2. Open the **Weekend Studio** tab in ComfyUI, name this computer, and click **Connect**. Enter the
   code it shows at **weekendstudio.app/#comfy**, on any device you're signed in on (on this
   computer, clicking that address fills the code in). Check the button names this computer, and
   click it.
3. Tick **Show in Weekend Studio** on the workflows you want. They appear in the **My ComfyUI** panel
   of every Weekend Studio app that can use them, with the settings you picked: a workflow that makes
   a picture from a prompt or from another picture shows in Images, Moods, Doc, Sketchbook and Animate;
   one that needs a mask or the whole canvas shows only in Images. Under **Show in**, untick an app to keep a workflow out of it.

You can skip the account on this computer or another one on the same network: in the tab, turn on
**Use without an account, from this computer or your network**. It's off until you turn it on. The tab
then shows a code (like `ABCD-EFGH-JKMN`); enter it in the **ComfyUI** panel of any Weekend Studio app,
in Chrome or Edge. The browser talks straight to ComfyUI: nothing goes through Weekend Studio.

These nodes connect a workflow to your document:

- **Weekend Image In**: the generation area, active layer, whole canvas, or a reference picture.
  Its `provided` output is yes when Weekend Studio sent the picture. A reference is optional, so
  connect `provided` to a Switch node to leave it out when none is sent.
- **Weekend Mask In**: the selection. White = the part to change.
- **Weekend Output**: the result, which becomes a new layer. An optional mask sets its
  transparency (white = visible).
- **Weekend Is Empty**: yes when a mask is empty. Use it with a Switch node.

Each input node has an optional `fallback`, so you can build and test the workflow in ComfyUI.

**3D models (0.6.0).** A workflow that ends in ComfyUI's own **Save 3D Model** (or **Save 3D**, or
**Preview 3D** when nothing saves) sends back the model instead of a picture. TRELLIS.2 and Hunyuan3D
workflows end that way. Weekend Studio's 3D app places it in the scene. It shows only in 3D, and 3D shows
nothing else. Only GLB files are sent. Save 3D Model writes your workflow into the file, and that is
taken out first, as it is from pictures.

## Starter workflows

Nine starters come with the node. They're in ComfyUI's **Templates**, under Extensions ›
comfyui-weekend-studio. Open one, then in the Weekend Studio tab choose **Use here and show it in
Weekend Studio**. ComfyUI offers each model file when you open a starter, and each starter has a note
on its canvas saying the same as below.

The picture starters all work the same way: **an empty area** gets a new picture from the prompt (and
the references), and **an area with something in it** is edited by the prompt. They show in Images,
Moods, Doc, Sketchbook and Animate. The 3D starters show only in Weekend Studio's 3D app.

| Starter | Makes | References | Models (about) | License |
|---|---|---|---|---|
| Flux3 Klein Edit | picture | up to 3 | 11 GB | FLUX Kommunity (gated) |
| Z-Image Turbo | picture | none | 12 GB | Apache 2.0 |
| Qwen Image 2.1 | picture | up to 3 | 17 GB | Qwen Research, non-commercial |
| Ideogram 4.6 | picture | up to 3 | 19 GB | Ideogram 4.6 Non-Commercial (gated) |
| MOSS-Image | picture | up to 3 | 13 GB | Apache 2.0 |
| MiniMax H3 Image | picture | up to 3 | 49 GB | MiniMax-H3-Image Community |
| TRELLIS.2 Prompt or Picture to 3D | textured 3D model | 1 picture | FLUX 3 Klein + 9 GB | FLUX Kommunity for the picture step |
| Pixal3D Prompt or Picture to 3D | textured 3D model | 1 picture | FLUX 3 Klein + 10 GB | MIT, FLUX Kommunity for the picture step |
| Hunyuan3D 2.1 Prompt or Picture to 3D (shape) | 3D shape, no texture | 1 picture | FLUX 3 Klein + 7.4 GB | Tencent Hunyuan Community |

A model's license is between you and the people who made it, not Weekend Studio. Read it before using
what you make commercially.

### Pictures

**Flux3 Klein Edit** edits the area with up to three reference pictures. On an empty area it makes a
new picture from the prompt and the references. It shows Prompt, Output megapixels, Seed and Steps.
It uses FLUX 3 Image Klein from Black Forest Labs (about 11 GB). The three files are gated: sign in to
Hugging Face and accept the FLUX Kommunity License on
[the model page](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy) first.

**Z-Image Turbo** makes a picture in 8 steps. An area with something in it is redrawn from it (image to
image): **Edit strength** says how much changes, from 1 (redraw everything) down to small values that
keep the picture. Z-Image Turbo works from text only, so it takes no reference pictures. It shows
Prompt, Output megapixels, Seed, Steps and Edit strength. Models:
[Comfy-Org/Z-Image-Turbo](https://huggingface.co/Comfy-Org/Z-Image-Turbo) (about 12 GB). Apache 2.0:
commercial use allowed.

**Qwen Image 2.1** makes or edits a picture with up to three reference pictures. It shows Prompt,
Output megapixels, Seed and Steps. Models:
[Comfy-Org/Qwen-Image-2.1](https://huggingface.co/Comfy-Org/Qwen-Image-2.1) (about 17 GB). Qwen
Research License: **non-commercial only**. Commercial use needs a separate license from Qwen; see
[the model page](https://huggingface.co/Qwen/Qwen-Image-2.1).

**Ideogram 4.6** makes or edits a picture with up to three reference pictures. On an edit, the pixels
it didn't change are put back (Snapback). It shows Prompt, Output megapixels, Seed and Steps.
Models (about 19 GB in all):
[ideogram-ai/Ideogram-4.6-dev-Comfy](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy),
[Comfy-Org/Qwen3-VL](https://huggingface.co/Comfy-Org/Qwen3-VL) (8B text encoder) and the FLUX.2 VAE from
[Comfy-Org/Flux-2-Dev](https://huggingface.co/Comfy-Org/Flux-2-Dev). The Ideogram model is gated: accept
its license on its page first. It is the Ideogram 4.6 **Non-Commercial** License.

**MOSS-Image** makes a picture with MOSS-Image. With an area or references, the MOSS-Image Edit LoRA
edits from them (up to three references). It shows Prompt, Output megapixels, Seed and Steps. Models:
[Comfy-Org/MOSS-Image](https://huggingface.co/Comfy-Org/MOSS-Image) (about 13 GB). Apache 2.0:
commercial use allowed.

**MiniMax H3 Image** makes or edits a picture with up to three reference pictures. It shows Prompt,
Output megapixels (up to 8), Seed and Steps. Models (about 49 GB, the largest starter):
[Comfy-Org/MiniMax-H3-Image](https://huggingface.co/Comfy-Org/MiniMax-H3-Image) and the 32B text encoder
from [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3). MiniMax-H3-Image Community
License: **it does not cover the European Union, the United Kingdom, South Korea or the United
States**. Elsewhere, commercial use needs MiniMax's written permission above 1 million USD a year in
revenue or for a hosted service, and a product that uses it must say "MiniMax-H3-Image". See
[the model page](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image).

### 3D models

All three take an optional picture from 3D and use it as it is. With no picture, FLUX 3 Image Klein
first makes one from the prompt: one object on a plain background, which they need. The background is
removed with BiRefNet ([Comfy-Org/BiRefNet](https://huggingface.co/Comfy-Org/BiRefNet)), then the 3D
model is built and Save 3D Model sends it back. They need the FLUX 3 Klein files above (gated, same
license step).

**TRELLIS.2 Prompt or Picture to 3D** (0.6.0) builds the shape and paints it with TRELLIS.2. It shows
Prompt, Picture seed, Shape seed, Detail, Faces and Texture size. TRELLIS.2 and its helpers come from
Comfy-Org on Hugging Face (about 9 GB more). It was built for a 24 GB graphics card. Start at Detail 1024.

**Pixal3D Prompt or Picture to 3D** works like the TRELLIS.2 starter with Pixal3D in its place: MoGe 2
measures the picture's field of view, then Pixal3D builds the shape and paints it. It shows Prompt,
Picture seed, Shape seed, Detail, Faces and Texture size. On a 24 GB card, Detail 1024 is the safe start,
and Faces 200,000 with Texture size 2048 keep the file light enough for the browser. Models:
[Comfy-Org/Pixal3D](https://huggingface.co/Comfy-Org/Pixal3D) and
[Comfy-Org/MoGe](https://huggingface.co/Comfy-Org/MoGe) (about 10 GB more). Pixal3D, MoGe and BiRefNet are MIT licensed.

**Hunyuan3D 2.1 Prompt or Picture to 3D (shape)** makes an untextured model: the shape only, since
Hunyuan3D 2.1's texture painter has no ComfyUI node. It shows Prompt, Picture seed, Shape seed, Steps,
Detail (start at 256) and Faces. Model: [Comfy-Org/Hunyuan-3D-2.1](https://huggingface.co/Comfy-Org/Hunyuan-3D-2.1)
(one 7.4 GB checkpoint). Tencent Hunyuan Community License: **it does not cover the European Union, the
United Kingdom or South Korea**, and services with more than 1 million monthly users need a license from
Tencent. See [the license](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE).

Weekend Studio never sends your ComfyUI a workflow. It sends a workflow id and the values of the
settings you chose to show, and your ComfyUI checks every value before it runs anything. Settings
that look like a file path, a web address or code can't be shown at all.

## Network and data

Exactly what this node sends, where, and when. The same list is in the tab, under **Network and
data**.

**Until you click Connect or turn on no-account mode, nothing leaves this computer.** Importing the node only adds the tab's
routes to ComfyUI's own server. It starts no other server and opens no outbound connection.

| When | Where to | What |
|---|---|---|
| You click **Connect** | Weekend Studio's functions (`<project>.supabase.co/functions/v1/comfy-pair`) | The name you typed for this computer. You get back a one-time code and a link, which opens in your browser for you to approve. The node then asks every few seconds until you approve or the code expires (10 minutes). |
| Approved | the same | A machine token comes back. It's kept in this node's own folder (below), readable by your user only. |
| Each start, and every 10 minutes while connected | `…/functions/v1/comfy-token` | The machine token, swapped for a short-lived pass onto the relay. |
| While connected | `wss://comfy.weekendindustries.app/hub` (one outbound WebSocket) | For every workflow you show: its name, the settings you picked (labels, groups, limits and current values, **prompt text included**), dropdown lists (for a model or LoRA setting, **the file names of your installed models**), node titles, and the names of nodes that aren't installed. Also this node's version and whether it's busy. Sent on connect and after each change. |
| During a run | the relay, and `https://comfy.weekendindustries.app/blob/…` | Progress, and errors in words. Paths under your home folder are shown as `~`. The result pictures, with the workflow and other metadata (PNG text, EXIF, XMP) removed. Input pictures come the other way. |

Never sent: the workflow graph, workflows you didn't show, your files and models themselves, or
this computer's own name (unless you typed it as the name).

**What Weekend Studio keeps:**

- the computer's name, with your account, until you remove it (Account → ComfyUI machines);
- the list of shown workflows above, on the relay, until you remove the computer or 30 days
  after it last connected;
- pictures of a run, until your browser has them (at most a day).

**No-account mode** (off until you turn it on; "same-computer mode" before 0.4.0): a small server on port
8189 (8189–8193) that answers only Weekend Studio's website: the Origin must be `https://weekendstudio.app`
(or its earlier address `https://weekendindustries.app`, or `https://studio.weekendindustries.dev`), and a
run must be JSON, which makes the browser ask first. From this computer, the Host must be
`127.0.0.1`/`localhost`. Since 0.4.0 it also listens on your network: a request from another computer
must name this one by its address (never a name) and carry the tab's code in `X-Weekend-Studio-Code`.
The code says where this ComfyUI is and holds a secret kept in `local.json`; **New code** makes another,
and every old one stops working. A computer that sends 20 different wrong codes in ten minutes is
refused for the next ten. If the network address can't be had, it listens on `127.0.0.1` only.
It answers Chrome's local-network check (`Access-Control-Allow-Private-Network`) for those
sites only. Chrome and Edge, on this computer or your network, go straight to ComfyUI with the code: nothing
goes through Weekend Studio and pictures go straight between the browser and ComfyUI.

**iPads and Safari (0.5.0).** They can't reach a computer on the network from a website, so while no-account
mode is on the node also keeps one outbound connection to `wss://comfy.weekendindustries.app`, with no
account: its own **guest hub**. It asks `https://comfy.weekendindustries.app/guest/start` once for a key (kept
in `guest.json`, below), trades it at `/guest/token` for a pass every hour, and sends the same workflow list
as a connected machine (the table above) plus a SHA-256 hash of the code, never the code itself. A device that
types the code in Weekend Studio appears in ComfyUI as "<device> wants to use this ComfyUI", and can use it only
after you click **Allow**; its runs then go through the relay like a connected machine's (the table above).
**New code** deletes `guest.json`, so the next connection is a new guest hub and every device let in before has
to ask again. A guest hub has smaller limits than an account (200 runs a day). If you're signed in, Weekend Studio records that a ComfyUI run was made for the
document you're in, so that document's AI label stays true. Nothing else about the run is sent.

**Stop:** **Disconnect** in the tab (this also removes the computer from your account), or remove
it in Weekend Studio. Turn no-account mode off in the tab (that also closes the guest connection); **New code**
lets every device go. Uninstalling the node and deleting
its folder removes everything it keeps.

## Where it keeps things

Never under ComfyUI's `user/` folder (ComfyUI serves that over HTTP). One folder per ComfyUI
install, private to your user (0700 / 0600):

- Windows: `%LOCALAPPDATA%\WeekendStudio\ComfyUI\<install>\`
- macOS: `~/Library/Application Support/Weekend Studio/ComfyUI/<install>/`
- Linux: `~/.config/weekend-studio/comfyui/<install>/` (or `$XDG_CONFIG_HOME`)

`<install>` comes from the ComfyUI folder's path, so two ComfyUIs never share a machine token.
Moving ComfyUI to another folder means connecting again. In Docker, put that folder (or
`$XDG_CONFIG_HOME/weekend-studio`) on a volume, or the token is lost with the container.

Inside: `machine.json` (the token), `install.json` (a random id for this install), `settings.json`
(the two switches), `local.json` (the no-account code's secret), `guest.json` (the guest hub's key, 0.5.0),
`workflows/` (what you showed). Version 0.2 kept the token and workflows in
`ComfyUI/user/default/weekend-studio/`; 0.3 moves them out on its first start.

## Who can use the tab's routes

The tab talks to ComfyUI's own server under `/weekend-studio/*`. Every route refuses a request
unless:

- it carries the header `X-Weekend-Studio: 1` (a page on another site can't add it: ComfyUI's
  CORS answer, even with `--enable-cors-header`, allows only `Content-Type` and `Authorization`);
- its Host is `127.0.0.1`, `localhost` or `[::1]` (so DNS rebinding fails), or a specific address
  ComfyUI was told to `--listen` on, or a name listed under `allowedHosts` in `settings.json` (below);
- its Origin, when the browser sends one, is the same as the Host.

With `--listen` on every address (`0.0.0.0`), the tab works only on the ComfyUI computer itself
(`http://127.0.0.1:8188`) unless you name the address you use under `allowedHosts`.

Two keys in this install's `settings.json` (in the folder above) are edited by hand, never by the tab:

    { "allowedHosts": ["studio-pc.local"], "localPort": 9200 }

`allowedHosts` lists extra names the tab's routes answer on (a reverse proxy, a LAN name).
`localPort` is where same-computer mode starts looking for a free port (default 8189; it tries five).
Restart ComfyUI after changing them.

## Testing without the app

The routes (each needs `-H 'X-Weekend-Studio: 1'` and a loopback Host):

- `GET /weekend-studio/status`
- `POST /weekend-studio/settings` (`{sameComputer?, autoSync?}`)
- `POST /weekend-studio/connect` (`{name?}`), then open the `approveUrl` it returns
- `POST /weekend-studio/disconnect`
- `GET` / `POST /weekend-studio/workflows` (publish takes `{name, prompt}`, where `prompt` is the
  API-format export)
- `POST /weekend-studio/test-run` (`{workflowId, values, images: {key: base64}}`)

`weekend_studio/service.json` says where Weekend Studio is. Generate it with
`node tools/write-service-json.mjs`. Its `publicAnonKey` is Supabase's public project key (the
same one the website ships), not a secret: every call is authorized by a one-time pairing secret
or by this computer's own machine token. A development copy writes its own (`--staging`; for a local
site, add a `localOrigins` list to it by hand). Nothing comes from environment variables.

## For Comfy Registry reviewers

What a scan of this package finds, and why:

- **An outbound WebSocket that receives `run` messages.** That is the product: the user's own
  browser, signed in to their Weekend Studio account, asks their own ComfyUI to run a workflow
  they published. It opens only after the user clicks Connect, and closes on Disconnect. The relay
  can only name a workflow the user published here and send values for the settings they chose
  to show. It can never send a graph, a file path or code (`runner.py`, `description.py`).
- **A second HTTP server** (`local_server.py`): off until the user turns on no-account mode in the
  tab, Origin- and Host-checked on every request. Since 0.4.0 it listens on the network too; a request
  from another computer needs the tab's code (`local_code.py`).
- **A UDP socket that sends nothing** (`local_code.py` `lan_address`): "connected" to a private
  address only to learn which of this computer's addresses the network sees, for the code.
- **A key-shaped string** in `weekend_studio/service.json`: `publicAnonKey`, Supabase's public
  project key (`sb_publishable_…`), published in every page of the website. It grants nothing by
  itself.
- **Unverified TLS** (`comfy_client.py` `own_tls_context`): only for this ComfyUI's own address
  when ComfyUI itself was started with `--tls-keyfile` (usually a self-signed certificate for
  127.0.0.1). Everything else is verified.
- **Base64 decoded and written to disk**: input pictures of a run, checked to be PNG, JPEG or
  WebP by their bytes, size-capped, written under `input/weekend-studio/<job>/` with names the node
  chooses, and deleted after the run.
- **Automatic upload of the open workflow**: only with "Update shown workflows automatically"
  turned on, and only for workflows this ComfyUI published itself.
- **No environment variables** (since 0.3.2). 0.2.0 was flagged under `policy-v0.6:
  credential-exfiltration`: it read `WEEKEND_STUDIO_API_KEY` (an override of the public key above,
  for development) near the relay connection. Every override is gone; where Weekend Studio is comes
  only from `service.json`. The only environment reads left are the OS's own folder names
  (`LOCALAPPDATA`, `XDG_CONFIG_HOME`) in `home.config_base`, to find the per-user settings folder.
  `tools/release-check.mjs` refuses a release that reads any other.

## Publishing to the Comfy Registry

Publisher `weekendindustries`; source at github.com/weekendindustries/comfyui-weekend-studio.

1. `node tools/write-service-json.mjs` writes the production `weekend_studio/service.json`.
2. `node tools/sync-fixtures.mjs` copies the shared test cases in (from the Weekend Studio repo).
3. `node tools/release-check.mjs` must say "Ready".
4. Bump `version` in `pyproject.toml` and `VERSION` in `weekend_studio/routes.py` together, then push to
   `main`. The GitHub Action (`.github/workflows/publish_action.yml`) publishes to the Registry
   whenever `pyproject.toml` changes, using the repository secret `REGISTRY_ACCESS_TOKEN`. By hand:
   `comfy node publish` from this folder.

`.comfyignore` leaves `tests/`, `tools/` and `.github/` out of the published package.

## Development

    python3 -m unittest discover -s tests -t .
    node --test tests/web_signature.test.mjs tests/web_rules.test.mjs

The HTTP, route and run-loop tests need aiohttp (ComfyUI ships it); without it they skip. The
shared test cases come from `packages/comfy/fixtures/` in the Weekend Studio repository;
`tests/fixtures/` is the synced copy, so the tests also run here on their own.

## License

MIT, copyright Weekend Industries. See `LICENSE`.
