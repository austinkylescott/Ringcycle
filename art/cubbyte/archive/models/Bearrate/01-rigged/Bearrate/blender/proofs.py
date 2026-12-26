"""Comparison sheets from finished renders: python blender/proofs.py. Needs Pillow. Crops are native pixels, enlarged without smoothing. Nothing is retouched."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]; V = ROOT / "validation"; C = V / "comparisons"
CONCEPT = next((ROOT / "references/ps1-concept").glob("*.png")); OFFICIAL = next((ROOT / "references/official-art").glob("*.png"))
NIGHT, PAPER = (38, 48, 62), (255, 255, 255)
FONT = ImageFont.load_default(20)


def load(path, back=NIGHT, size=None):
    im = Image.open(path).convert("RGBA"); out = Image.new("RGBA", im.size, (*back, 255)); out.alpha_composite(im); out = out.convert("RGB")
    return out.resize((size, size), Image.Resampling.LANCZOS) if size and out.width != size else out


def sheet(path, cells, columns, width=None):
    """cells: (label, image). All cells take the size of the largest, or `width`."""
    cells = [(t, im if not width else im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS)) for t, im in cells]
    w, h = max(im.width for _, im in cells), max(im.height for _, im in cells) + 34; rows = (len(cells) + columns - 1) // columns
    out = Image.new("RGB", (columns * w + (columns - 1) * 6, rows * h), (17, 25, 41)); draw = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(cells):
        x, y = i % columns * (w + 6), i // columns * h; out.paste(im, (x, y + 34)); draw.text((x + 10, y + 5), label, font=FONT, fill="white")
    Path(path).parent.mkdir(parents=True, exist_ok=True); out.save(path)


def crops(path, one, two, pairs, zoom):
    cells = []
    for label, a, b in pairs:
        for name, im, box in ((one[0], one[1], a), (two[0], two[1], b)):
            cut = im.crop(box); side = max(cut.size); cells.append((f"{name}: {label}", cut.resize((round(cut.width * zoom / side), round(cut.height * zoom / side)), Image.Resampling.NEAREST)))
    sheet(path, cells, 2 if len(pairs) < 3 else 4)


concept, model = load(CONCEPT), load(C / "Concept.png"); drawing, posed = load(OFFICIAL, PAPER, 1254), load(C / "Illustration.png", PAPER)
sheet(C / "Direct.png", [("PS1 concept", concept), ("Model, same camera and pose", model)], 2)
sheet(C / "Triptych.png", [("Official illustration", drawing), ("PS1 concept", concept), ("Model", model)], 3)
sheet(C / "Character.png", [("Official illustration", drawing), ("Model in the illustration's pose", posed)], 2)
a, b = ("PS1 concept", concept), ("Model", model); same = lambda label, box: (label, box, box)
crops(C / "Faces.png", a, b, [same("older", (190, 160, 550, 490)), same("younger", (730, 265, 1050, 540))], 900)
crops(C / "Hands-feet.png", a, b, [same("older, raised", (40, 460, 300, 720)), same("younger, raised", (1000, 340, 1220, 560)), same("older, hanging", (380, 720, 650, 1010)), same("younger, hanging", (690, 740, 930, 1000)),
                                 same("older, feet", (80, 920, 640, 1130)), same("younger, feet", (680, 920, 1170, 1120))], 480)
crops(C / "Chests.png", a, b, [same("older", (250, 470, 670, 820)), same("younger", (690, 480, 1030, 820))], 900)
crops(C / "Character-faces.png", ("Official illustration", drawing), ("Model", posed), [("older", (60, 130, 560, 500), (45, 170, 545, 540)), ("younger", (700, 220, 1080, 530), (690, 260, 1070, 570))], 900)
Image.blend(concept, model, .5).save(C / "Overlay.png")
frames = [concept.resize((760, 760)), model.resize((760, 760))]; frames[0].save(C / "Blink.gif", save_all=True, append_images=frames[1:], duration=600, loop=0)
sheet(V / "Atlases.png", [(n, load(ROOT / f"blender/textures/{n}.png").resize((768, 768), Image.Resampling.NEAREST)) for n in ("Older", "Younger")], 2)
for folder, name, columns in (("a-pose", "Views", 5), ("articulation", "Poses", 5)):
    sheet(V / f"{name}.png", [(p.stem, load(p, (36, 48, 72))) for p in sorted((V / folder).glob("*.png"))], columns, 400)
for body in ("Older", "Younger"):
    sheet(V / f"Closeups-{body}.png", [(p.stem.split("-")[1], load(p, (36, 48, 72))) for p in sorted((V / "close").glob(f"{body}-*.png"))], 5, 400)
# study sheets: the model's own orthographic renders, not a source
views = {n: load(V / f"a-pose/{n}.png", (36, 48, 72)) for n in ("Front", "Left", "Right", "Rear", "Top", "Underside")}
for i, body in enumerate(("Older", "Younger")):
    half = lambda im: im.crop((i * 480, 0, 480 + i * 480, 960))
    sheet(ROOT / f"references/orthographic/{body}-Reconstruction.png", [(f"{n}, from the model", half(views[n])) for n in views], 6)
