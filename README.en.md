<div align="center">

# Prompt2Toy

**Turn one character into a desk figurine and a matching MX keycap.**

[中文](README.md) · **English** · [Get the skill](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/full-color-figurine.zip) · [All downloads](https://github.com/2172711631-wq/Prompt2Toy/releases/tag/v0.1.0) · [MIT](LICENSE)

</div>

| Nap · Orange tabby | Cocoa · Winter penguin |
| :---: | :---: |
| <img src="docs/images/nap-keycap.png" alt="Sleeping tabby on a navy MX keycap" width="360"> | <img src="docs/images/cocoa-keycap.png" alt="Penguin holding cocoa on a teal MX keycap" width="360"> |
| [Download 1U keycap](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/nap-keycap.zip) · 18.11 mm tall | [Download 1U keycap](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/cocoa-keycap.zip) · 23.36 mm tall |
| <img src="docs/images/nap-figure.png" alt="Sleeping tabby figurine" width="310"> | <img src="docs/images/cocoa-figure.png" alt="Cocoa penguin figurine" width="310"> |
| [Download 45 mm figurine](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/nap-figure.zip) | [Download 45 mm figurine](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/cocoa-figure.zip) |

*Blender renders of the exported geometry. Physical samples and switch fit have yet to be tested.*

## Start with a gesture

> A penguin in a red hat holds a cup of cocoa in both flippers. Two marshmallows float on top. Make a 45 mm desk toy and a matching Esc key.

Prompt2Toy is a free local modeling toolkit and AI agent skill. Your agent translates an idea into an editable JSON recipe. Python joins the solids, builds the base, maps the palette and exports the model. The keycap builder resizes the character independently of the MX socket.

**You can run both examples without an AI account or API key.** Your chosen agent may have its own fees. Try changing `sea` in the [tabby recipe](examples/nap.json) to `#12685B` and rebuild to give it a pine-green base.

## Design with an agent

1. Extract the [skill ZIP](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/full-color-figurine.zip). Keep the entire `full-color-figurine` folder together.
2. Open the folder with an agent that can read files and run commands. In Codex you can also place that folder under `~/.codex/skills/` and start a new session. Back up any older copy first.
3. Try this prompt. The detailed skill references are in Chinese. Ask the agent to work in your language.

~~~text
Read SKILL.md and follow the full-color-figurine workflow.
Make a seal in a blue scarf holding an orange, with visible tail flippers.
Write a new recipe, build a 45 mm figurine including the round base and
a matching 1U MX keycap. Check the grip and socket. Export both OBJ ZIPs.
If Blender is available, reopen the files and show front, rear and bottom views.
~~~

## Run the examples yourself

Open a terminal in the project folder. Use Python 3.12 for the tested setup. Use `python3` to create the environment if needed.

~~~sh
python -m venv .venv
~~~

Activate with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS and Linux.

~~~sh
python -m pip install -r requirements.txt
python -B scripts/selftest.py
python scripts/build.py examples/nap.json keycap OUT/nap --texture 1024
python scripts/build.py examples/cocoa.json figure OUT/cocoa --height 45
~~~

Choose a fresh output directory for every revision. The default texture is 8192 × 8192. Use `--texture 1024` for faster drafts.

**Optional Blender pass.** Install Blender and add `--blender blender`. If Blender is outside PATH, use the quoted executable path as the last argument.

~~~sh
python scripts/build.py examples/cocoa.json keycap OUT/cocoa-key --blender blender
~~~

| Output | What you get |
|---|---|
| `print.zip` | OBJ + MTL + PNG. Keep the files together and interpret OBJ coordinates in millimetres. |
| `recipe.json`, `color.png` | Editable shapes and palette. Surfaces using the same colour may share UV space. |
| `build.json` | Dimensions, volume, triangles and socket section checks where applicable. |
| `proof/model.blend` | Optional Blender file with a joined mesh and packed colour texture. |
| `proof/*.png`, `proof/inspection.json` | Seven views and diagnostics from the re-imported file. |

## Test the socket first

<img align="right" src="docs/images/socket.png" width="215" alt="MX cross socket and underside cavity">

The 1U design targets conventional full-height MX switches. It checks the socket at five heights and estimates clearance with a 19.05 mm pitch and 18.16 mm neighbouring key. Print a [blank](https://github.com/2172711631-wq/Prompt2Toy/releases/download/v0.1.0/mx-blank.zip) in your intended material and test insertion, travel and return.

~~~sh
python scripts/build.py examples/mx-blank.json keycap OUT/fit --clearance 0.03
~~~

This example opens the recess by 0.03 mm per side. Adjust to measured tolerances and never force a tight fit. See [MX dimensions](references/mx.md).

<br clear="right">

## Design notes

- [Recipes](references/recipe.md) combine ellipsoids, rounded boxes, cylinders, hulls and tubes into one solid. For example, `["ball","milk",[0,0,5],[7,6,5]]` creates an ellipsoid centred at (0, 0, 5) with radii 7, 6 and 5 in the named palette colour. Z points up and the front faces −Y.
- [Concepts](references/concept.md) and [finishing](references/finishing.md) cover multiview alignment, colours, anatomy and complex sculpts. Detailed characters require extra modeling work.
- [Inspection](references/qa.md) supports trusted local GLBs for diagnostics and this tool's own ZIPs for read-back. Static stability estimates and sampled thickness checks have limits. Test physical prints before production.

Tested locally with Windows, Python 3.12, Manifold3D 4.0, NumPy 2.5.3, Pillow 13 and Blender 5.2 Alpha. For [issues](https://github.com/2172711631-wq/Prompt2Toy/issues), include a minimal shareable recipe, software versions and error message. Remove local paths and private assets.

[MIT license](LICENSE) · Third-party dependencies and imported assets retain their own licenses.
