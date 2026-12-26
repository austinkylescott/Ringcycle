"""Prepare a character job, check its package and promote it (Python 3.10+, Pillow).

  python scripts/character_pass.py start cubbyte Bearrate build-a --base new --beside LEOM OGRE MONZ
  python scripts/character_pass.py check PACKAGE
  python scripts/character_pass.py promote PACKAGE      only after the user approves
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import struct
import sys

ART = Path(__file__).resolve().parents[1] / "art"
# Measured on all 178 models of Digimon World: 508 to 731 triangles in the middle 80%, one texture of at most 256 x 128,
# at most 114 colours. See docs/agents/digimon-library.md.
TRIANGLES, TEXTURE, COLOURS = 900, (256, 128), 128
LOCKS = "Shape Paint Pose".split()
PROOFS = ["Lineup*.png", "Pins*.png", "Views.png", "Faces.png", "Poses.png", "Illustration.png", "Spin.mp4"]
PROOFS += [f"Stage-{shot}.png" for shot in "Game GameZoom Front ThreeQuarter Side Back Face*".split()]


def name(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value):
        raise argparse.ArgumentTypeError("Use a single name with letters, digits, - or _")
    return value


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def start(args):
    family = ART / args.family
    source = family / "current" / args.form
    if args.base != "new" and not (source / args.base / args.form).is_dir():
        raise ValueError(f"Missing baseline {source / args.base / args.form}")
    art = source / f"{args.form}-Official-Art-{args.official}.png"
    if not art.is_file():
        raise ValueError(f"Missing {art}")
    job = family / "candidates" / args.form / args.job
    if not job.resolve().is_relative_to(ART.resolve()):
        raise ValueError("Candidate outside art directory")
    job.mkdir(parents=True, exist_ok=False)
    (job / ".gdignore").touch()
    package = job / args.form
    for folder in ("blender/textures", "godot", "references", "validation/locks"):
        (package / folder).mkdir(parents=True)
    copy = package / "references" / art.name
    shutil.copyfile(art, copy)
    record = dict(family=args.family, form=args.form, job=args.job, baseline=args.base, beside=args.beside,
                  references={copy.relative_to(package).as_posix(): digest(copy)})
    (package / "pass.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")
    print(package)


def glb_report(path):
    from PIL import Image

    data = path.read_bytes()
    try:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", data[:20])
    except struct.error:
        raise ValueError("Invalid GLB header") from None
    if (magic, version, length, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Invalid GLB header")
    model, blob = json.loads(data[20:20 + size]), data[28 + size:]
    for key in ("meshes", "skins", "animations", "materials", "textures", "images"):
        if not model.get(key):
            raise ValueError(f"GLB missing {key}")
    if model.get("cameras") or "KHR_lights_punctual" in model.get("extensions", {}):
        raise ValueError("Remove studio cameras and lights")
    nodes, bodies = model.get("nodes", []), len(model["skins"])
    names = [n.get("name") for n in nodes]
    joints = {j for s in model["skins"] for j in s["joints"]}
    objects = {n for i, n in enumerate(names) if i not in joints}
    twice = sorted({names[j] for j in joints if names[j] in objects - {None}})  # the two rigs of a pair may share bone names
    if twice:
        raise ValueError("Bone and object share a name, so Godot renames one: " + ", ".join(twice))
    held, queue = set(), list(joints)
    while queue:
        node = nodes[queue.pop()]
        queue += node.get("children", [])
        if "mesh" in node and "skin" not in node:
            held.add(node["mesh"])
    triangles, problems = 0, []
    for i, mesh in enumerate(model["meshes"]):
        needed = {"POSITION", "NORMAL", "TEXCOORD_0"} | (set() if i in held else {"JOINTS_0", "WEIGHTS_0"})
        for part in mesh["primitives"]:
            attrs = part["attributes"]
            if part.get("mode", 4) != 4 or not needed <= attrs.keys():
                raise ValueError(f"{mesh.get('name')}: expected textured triangles, skinned or held by a bone")
            if "COLOR_0" in attrs or "TEXCOORD_1" in attrs:
                raise ValueError(f"{mesh.get('name')}: holds vertex colours or a second UV map. Export with character_paint.py")
            triangles += model["accessors"][part.get("indices", attrs["POSITION"])]["count"] // 3
    if triangles > TRIANGLES * bodies:
        problems.append(f"{triangles} triangles for {bodies} bodies, at most {TRIANGLES} each")
    if len(model["images"]) > bodies:
        problems.append(f"{len(model['images'])} textures for {bodies} bodies, one each")
    for image in model["images"]:
        view = model["bufferViews"][image["bufferView"]]
        at = view.get("byteOffset", 0)
        with Image.open(io.BytesIO(blob[at:at + view["byteLength"]])) as picture:
            colours = len(picture.convert("RGB").getcolors(picture.width * picture.height))
            print(image.get("name", "texture"), picture.size, colours, "colours")
            if picture.width > TEXTURE[0] or picture.height > TEXTURE[1]:
                problems.append(f"texture {picture.size}, at most {TEXTURE}")
            if colours > COLOURS:
                problems.append(f"{colours} colours, at most {COLOURS}")
    print(triangles, "triangles,", bodies, "bodies,", len(model["animations"]), "clips")
    if problems:
        raise ValueError("Outside what Digimon World used: " + "; ".join(problems))


def check(package):
    form = package.name
    if not (package / "pass.json").is_file():
        raise ValueError("Missing pass.json. Packages in the archive predate this check")
    info = json.loads((package / "pass.json").read_text(encoding="utf8"))
    if info["form"] != form:
        raise ValueError("Wrong form for pass.json")
    for rel, expected in info["references"].items():
        if digest(package / rel) != expected:
            raise ValueError(f"Changed reference {rel}")
    required = ["README.md", f"blender/{form}.blend", f"godot/{form}.glb", "blender/textures/*.png"]
    required += ["validation/" + p for p in PROOFS] + [f"validation/locks/{lock}.json" for lock in LOCKS]
    missing = [p for p in required if not any(f.is_file() and f.stat().st_size for f in package.glob(p))]
    if not (package.parent / ".gdignore").is_file():
        missing.append("../.gdignore")
    if missing:
        raise ValueError("Missing or empty: " + ", ".join(missing))
    glb_report(package / f"godot/{form}.glb")
    print("Files and GLB passed. This cannot judge likeness, look at the pictures")


def promote(package):
    """Move a chosen candidate to current and its baseline to the archive. The user decides when."""
    check(package)
    info = json.loads((package / "pass.json").read_text(encoding="utf8"))
    form, base = name(info["form"]), name(info["baseline"])
    family = ART / name(info["family"])
    job = family / "candidates" / form / name(info["job"])
    if package.parent != job.resolve():
        raise ValueError(f"Not the candidate recorded in pass.json: {job}")
    numbered = [p for p in (family / "current" / form).iterdir() if re.match(r"\d+-", p.name)]
    if [p.name for p in numbered] != ([] if base == "new" else [base]):
        raise ValueError("Current no longer matches the baseline. Reconcile before promotion")
    archive = family / "archive/models" / form
    used = [int(p.name.split("-")[0]) for p in [*numbered, *(archive.iterdir() if archive.is_dir() else ())] if re.match(r"\d+-", p.name)]
    moves = [(p, archive / p.name) for p in numbered]
    target = family / "current" / form / f"{max(used, default=0) + 1:02}-rigged"
    moves.append((job, target))
    for _, dest in moves:
        if dest.exists():
            raise ValueError(f"Already exists: {dest}")
    done = []
    try:
        for source, dest in moves:
            dest.parent.mkdir(parents=True, exist_ok=True)
            source.rename(dest)
            done.append((source, dest))
    except OSError as exc:
        for source, dest in reversed(done):
            dest.rename(source)
        raise ValueError(f"Nothing moved. Close programs using the package and retry: {exc}") from exc
    for source, dest in done:
        print(source.relative_to(ART), "->", dest.relative_to(ART))
    for folder in (job.parent, job.parent.parent):
        if not any(folder.iterdir()):
            folder.rmdir()
    print("Update the family README, then check", target / form)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("start")
    for arg in ("family", "form", "job"):
        init.add_argument(arg, type=name)
    init.add_argument("--base", required=True, type=name, help="current numbered folder or new")
    init.add_argument("--beside", required=True, nargs="+", type=name, help="the Digimon this character is judged beside")
    init.add_argument("--official", type=name, default="v2")
    for command in ("check", "promote"):
        commands.add_parser(command).add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "start":
            start(args)
        else:
            globals()[args.command](args.package.resolve())
    except (ImportError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
