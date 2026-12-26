# Ways to turn official art into a PS1-style model

**Decided on 2026-12-24:** the user chose the recommended method, an agent in live Blender, and [live Blender](../agents/blender-live.md) covers the setup. The official server was installed and tested on Windows 11 with Blender 5.3.1. This page is the record of why.

**Changed on 2026-12-26:** the base bodies, drawn target sheets and grey-model approval recommended below did not give the wanted look. The `art-to-model` skill replaces them. It paints a simple body directly from the official art and judges it beside real Digimon World models.

Researched 2026-12-24. Prices are in US dollars and change often. "Official" means I read the maker's own page. "Secondhand" means a third party reported it. Licence notes are a reading of the text, not legal advice.

## Recommendation

**Use an agent in a live Blender session, starting from a rigged body you already own.** Reshape that body for each new character instead of building from nothing.

1. **Connection:** try the official Blender MCP server first. Fall back to the community one if it will not run on Windows.
2. **Starting point:** strip Bearrate's younger bear and Cubbyte down to plain base bodies. Cubbyte, Bearrate, Bearchive and Orphanode are all upright bears with three-clawed paws. Logibear is too different and needs its own body.
3. **Reference:** a front, side and back sheet drawn from the illustration, approved by the user before modelling.
4. **Approval:** the user approves a plain grey model before any texture work.
5. **Cost:** no new subscription is needed beyond the agent and an image generator.

MCP alone will not fix the last run. That agent could already run any Blender code and look at renders. What MCP adds is one open scene that the user and the agent both see and can both change. The base body, the turnaround and the early approval address the actual causes.

## What went wrong with Bearrate

- One painted view left the back, sides and depth to guesswork.
- 71 scored rounds measured the match to the concept. The user judged mood, mass and style.
- The shape lived in Python numbers, so the user could not nudge a shoulder directly.
- The user first saw the big problems on finished models.

## Comparison

| Method | Cost | Can you sell a game with it? | Fit |
| --- | --- | --- | --- |
| **Agent + Blender MCP + own base body** | Server free, agent usage extra | Yes, it is your own model | **Best** |
| Agent + Blender MCP from nothing | Same | Yes | Weak on creatures, see evidence |
| Meshy for a rough form | $20 a month for Pro | Paid: you own the output. Free: Meshy owns it and licenses it as CC BY 4.0 | Optional form reference |
| Tripo for a rough form | API about $0.20 to $0.50 a model, more for P2 | Paid users generally get all rights. Free: Tripo keeps them | Optional, cheapest to try |
| Rodin for a rough form | $30 a month for Creator, or about $0.75 a model by API | Creator lists "any use". Free is unclear | Optional |
| Hunyuan3D on your own GPU | Free | **Not safely.** Outputs may not be used or distributed in the EU, UK or South Korea | Avoid |
| TRELLIS.2 on your own GPU | Free | Uncertain. The model is MIT, but its nvdiffrast dependency is non-commercial | Avoid for now |
| Free or cheap base packs | $0 to $25 | Yes for those checked | Humans mostly, your own bears fit better |
| Artist commission | Listings from about $25 to $250 | Depends on the contract | Good backup for one base body |
| Modelling by hand in Blockbench | Free | Yes | Not what the user wants |

## Blender MCP servers

| | Official, Blender Lab | Community, MCP for Blender |
| --- | --- | --- |
| Cost | Free | Free. Paid tier for generation, secondhand |
| Licence | GPL 3 or later, official | GPL 3, official. Older versions were MIT |
| Blender | 5.1 or newer, official | 3.0 or newer |
| Needs | Python 3.10+, official. `uv` and `git` for the install | `uv`, Python 3.10+ |
| Sees the scene | Window and viewport screenshots, renders | `look`: camera, set angles, wireframe and more |
| Extra | Searches the Blender manual and Python API. Can open files in the background | Can call Tripo, Meshy, Rodin and Hunyuan3D |
| Data sent out | None found in the source of 1.0.3 | A small anonymous usage record by default. `DISABLE_TELEMETRY=true` stops it. Prompts and screenshots only if you opt in |
| Windows | Works, tested here | Reported working on Blender 5.2, secondhand |

- **Why official first:** it can look up the Python API, and API mismatches cause most failures in the benchmark below.
- **Safety:** both let the agent run any Python in Blender. Blender Lab warns that there are no guards and suggests a virtual machine. The community add-on's socket has no password, so keep it on localhost. Its `BLENDER_MCP_SAFE_MODE=1` blocks file and network access. Work on copies and commit often.
- **Do not run both.** They use the same port, 9876.
- **Licence effect:** GPL covers the tools. It does not cover models you make with them.

## Evidence that agents can do this

The evidence is thin. I found no study that scores agents on characters.

- **3DCodeBench** tested 12 models writing Blender code. Failures came mostly from API mismatches, and good renders still had floating or disconnected parts. An agent criticising its own renders barely changed the result.
- **Planner, Actor, Critic** used Blender MCP on a cake, a table and a car. Quality levelled off or got worse after about three rounds. The authors say human direction helped, without numbers.
- **LL3M** made some creatures, but reported flaws such as disconnected geometry.
- **Character Kit** is a free kit by a game developer that uses the method recommended here. Claude reshapes a rigged frog in Blender from generated reference images. It suits a trial for ideas, but its page states no licence, so do not ship its frog.

This supports two rules. Start from a sound body, and stop for the user's eye after a few rounds instead of scoring dozens.

## Image-to-3D services

Treat these as a rough shape to look at, not as the final mesh. None targets hand-made PS1 topology.

- **Meshy:** takes up to four images of one character. It can remesh down to 100 polygons and has its own MCP server for Claude Code. Annual billing was discounted at the time. Meshy may train on your uploads unless you opt out by email.
- **Tripo:** takes front, left, back and right views. Smart low-poly costs $0.10 more, goes down to 500 triangles and works on H3.1 but not H3.5. The terms do not say outright that API customers count as paid users. Ask before shipping. Plan prices are secondhand at $20 a month for Pro.
- **Rodin:** takes up to five images and has a face target from 500 up.
- **Hunyuan3D:** needs 6 GB for shape alone in version 2, and would run on this RTX 4090. The licence still rules it out for a game sold worldwide.
- **TRELLIS.2:** needs 24 GB and is tested only on Linux. I did not confirm whether the non-commercial part is needed to make the mesh or only to render it.

**Ownership:** the US Copyright Office says prompts alone do not make you the author of AI output. Your own drawing, and human shaping of the result, strengthen a claim. I did not check store rules on disclosing AI content.

## Style target

Measured on all 178 Digimon World models, see [the library](../agents/digimon-library.md): 644 triangles in the middle, one texture of at most 256 x 128, smooth shading, detail in the paint. The earlier guess of 500 to 1,000 triangles was close, but our models used up to 1,650 and carried far too little paint.

## Trial

**Orphanode** comes first. It is one bear with a build close to Cubbyte's, and its hood, cloak and scythe test new parts. The method works if the user approves the grey model within two feedback rounds.

If it fails there, make one Tripo or Meshy model from the approved turnaround and use it as a form guide. If that also fails, commission one base body.

## Not confirmed

- Blender's own web pages, Claude's connector page and Tripo's main site refused automated reading. Details from them are secondhand.
- Claude Code's cost for this work. One creator reported about $2.30 to $29.30 for a single prompt at different effort levels.
- Quality of any service on this art. Nothing was generated or bought.

## Sources

- Blender MCP: [Anthropic announcement](https://www.anthropic.com/news/claude-for-creative-work), [community repo](https://github.com/ahujasid/mcp-for-blender), [its data terms](https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/TERMS_AND_CONDITIONS.md). Secondhand: [StraySpark comparison](https://www.strayspark.studio/blog/official-blender-mcp-server-comparison-2026), [Bake3D guide](https://bake3d.ai/guides/blender-mcp), [Claude Code setup](https://aiartimind.com/claude-code-blender/), [Windows walkthrough](https://playbook.arub.ai/en/blender-mcp-modeling/)
- Official pages to check by hand: [Blender Lab MCP](https://www.blender.org/lab/mcp-server/), [its repository](https://projects.blender.org/lab/blender_mcp)
- Meshy: [pricing](https://www.meshy.ai/pricing), [terms](https://www.meshy.ai/terms-of-use), [multi-image API](https://docs.meshy.ai/en/api/v2/multi-image-to-3d), [MCP](https://docs.meshy.ai/en/api/remote-mcp)
- Tripo: [API pricing](https://developers.tripo3d.ai/en/pricing), [terms](https://developers.tripo3d.ai/en/terms), [image to model](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard), [multiview](https://developers.tripo3d.ai/en/docs/generation-multiview-to-model/standard). Secondhand: [CostBench](https://costbench.com/software/ai-3d-generation/tripo-ai/)
- Rodin: [pricing](https://hyper3d.ai/pricing), [terms](https://hyper3d.ai/legal/terms), [API](https://docs.hyper3d.ai/en/api-specification/rodin-gen2-5)
- Local models: [Hunyuan3D 2 licence](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-2/main/LICENSE), [2.1 licence](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-2.1/main/LICENSE), [TRELLIS.2](https://github.com/microsoft/TRELLIS.2), [nvdiffrast licence](https://github.com/NVlabs/nvdiffrast/blob/main/LICENSE.txt)
- Studies: [3DCodeBench](https://arxiv.org/html/2606.01057v1), [Planner, Actor, Critic](https://arxiv.org/html/2601.05016v1), [LL3M](https://arxiv.org/html/2508.08228v1)
- Bases and artists: [Character Kit](https://mooskidev.itch.io/character-kit), [Quaternius monsters, CC0](https://quaternius.com/packs/ultimatemonsters.html), [PSX bases](https://ink-ribbon.itch.io/psx-rigged-character-bases), [CSAF sampler](https://csaf.itch.io/psx-characters-sampler), [itch.io artist listing](https://itch.io/t/7728978/artist-for-hire-stylized-low-poly-pixel-art-characters-and-creatures), [Fiverr PS1 listing](https://www.fiverr.com/charlie_vtuber/create-retro-3d-low-poly-ps1-ps2-psx-n64-style-character-for-games-and-animation), [Blockbench](https://www.blockbench.net/)
- Style and law: [Digimon World upload](https://sketchfab.com/3d-models/digimon-world-1-player-and-agumon-b3105bc5d12645c9880e0e41ae8b1076), [Copyright Office Part 2](https://www.copyright.gov/newsnet/2025/1060.html)
