# Live Blender

The agent works in an open Blender window through Blender Lab's official MCP server. The user can watch it, turn the view and move things by hand.

## Every session

Run these from the repository root. `python` stands for any Python 3.10+, see the last section.

```sh
python scripts/blender_live.py open PACKAGE/blender/FORM.blend
python scripts/blender_live.py status
```

`open` starts Blender with the add-on's port open for that window only. It refuses models in `current` and `archive`. The tools then appear as `mcp__blender__*`. If they do not, the server is not registered for the session, see the last section.

**The user may have changed the scene.** Read the current state of a part before you edit it, and edit from there. Never rebuild a part from old numbers, and never reload the file over unsaved work.

**Save after every accepted round** with `bpy.ops.wm.save_mainfile()`. Before a risky edit, save a copy beside it with `save_as_mainfile(filepath=..., copy=True)`. **One live job at a time.** The registered server talks to port 9876, so two agents would edit the same window. If `status` says `listening` before you opened anything, ask whose window it is.

**Leave the window open at a gate** so the user can look around. Close it at the handoff, after saving, and only if you opened it.

## Looking at the model

Viewport screenshots show whatever the view happens to frame, often a small figure in a large grid. Use them to check the scene. Judge the character with `scripts/character_views.py`, which frames it from fixed sides and does not change the open file:

```python
import runpy
views = runpy.run_path(r"REPO/scripts/character_views.py")
views["sheet"](r"OUT.png", bodies=["Body"], refs=[r"official.png", r"concept.png"])   # eight sides, grey
views["match"](r"OUT.png", refs=[r"concept.png"])                                     # concept, model, both overlaid
views["spin"](r"OUT.mp4")                                                             # one turn in five seconds
```

Pass `look="texture"` for paint and `frame=` for a posed frame. `match` looks through a scene camera named `Match`. Use absolute paths, then read the image file. Each takes a few seconds. The same commands work on a saved file without a window, see the script's header.

## Things that go wrong

- An operator that does nothing usually had the wrong mode, active object or selection. Set all three first.
- In edit mode use `bmesh`, and write it back with `bmesh.update_edit_mesh`.
- Assign what you want back to `result`. Printed text comes back too.
- Look up unfamiliar calls with `search_api_docs`. Search for one word, since a dotted path often finds nothing.
- One call has to finish within five minutes. Run long renders in a background Blender on a saved copy.
- The render tools keep only the file name and write into Blender's temporary folder.

## Safety

The server runs any Python it is given, with the user's rights and no password. `open` therefore starts it for one window, on this computer only. Leave the add-on's Auto Start off. Read any script or .blend from outside before opening it here, and leave Blender's script auto-run off.

## Setup, once per computer

Tested on Windows 11 with Blender 5.3.1 and server 1.0.3.

1. Install `uv`, then clone the server at a fixed version: `git clone --depth 1 --branch v1.0.3 https://projects.blender.org/lab/blender_mcp.git TOOLS/blender_mcp`. Run `uv sync --directory TOOLS/blender_mcp/mcp`.
2. Build and install the add-on:
   `blender -b --command extension build --source-dir TOOLS/blender_mcp/addon/blender_mcp_addon --output-dir TEMP`
   `blender -b --command extension install-file --repo user_default --enable TEMP/mcp-1.0.3.zip`
3. Register the server for this project. The command is `TOOLS/blender_mcp/mcp/.venv/Scripts/blender-mcp.exe`, with `BLENDER_PATH` set to the Blender program. In T3 Code use `t3_mcp_server_update` with the project's id. In plain Claude Code use `claude mcp add`. New threads pick it up, running ones do not.

The repository's scripts need Pillow, and `concept_fit.py` needs more. With `uv` no other Python is needed:
`uv run --no-project --with pillow python scripts/character_pass.py ...`
