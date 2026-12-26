"""Prepare isolated character work and check the package before review (Python 3.10+)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys

ART = Path(__file__).resolve().parents[1] / "art"
VIEWS = "Front Rear Left Right ThreeQuarter BackQuarter Top".split()
POSES = "Left Right Up Down Raise Reach Flex Stride Crouch Guard".split()
TARGET = "Front Side Back ThreeQuarter HeadFront HeadSide HeadThreeQuarter".split()
LOCKS = "Head Body Pose Paint".split()
STAGE = "Game GameZoom Front ThreeQuarter Side Back Face*".split()


def name(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value):
        raise argparse.ArgumentTypeError("Use a single name with letters, digits, - or _")
    return value


def one(folder, pattern):
    matches = list(folder.glob(pattern))
    if len(matches) != 1:
        raise ValueError(f"Expected one {folder / pattern}, found {len(matches)}")
    return matches[0]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def start(args):
    family = ART / args.family
    source = family / "current" / args.form
    baseline = source / args.base / args.form
    if args.base != "new" and not baseline.is_dir():
        raise ValueError(f"Missing baseline {baseline}")
    concept = baseline / "validation/comparisons/Concept.png"
    previous = digest(concept) if args.base != "new" else None
    inputs = {}
    for key, tag, version in [("ps1-concept", "PS1", args.concept),
                              ("official-art", "Official-Art", args.official)]:
        ref = one(source, f"{args.form}-{tag}-{version}.png")
        inputs[f"references/{key}/{ref.name}"] = ref

    job = family / "candidates" / args.form / args.job
    if not job.resolve().is_relative_to(ART.resolve()):
        raise ValueError("Candidate outside art directory")
    job.mkdir(parents=True, exist_ok=False)
    (job / ".gdignore").touch()
    package = job / args.form
    for folder in ["blender/textures", "blender/fit", "godot/preview", "references/construction",
                   "references/target", "validation/locks", "validation/a-pose", "validation/articulation",
                   "validation/wireframe", "validation/uv-checker", "validation/comparisons",
                   "validation/turntable"]:
        (package / folder).mkdir(parents=True, exist_ok=True)
    for dest, ref in inputs.items():
        (package / dest).parent.mkdir(parents=True)
        shutil.copyfile(ref, package / dest)
    if args.base != "new":
        for pattern in ("blender/*.py", "blender/fit/*", "godot/project.godot", "godot/preview/*"):
            for file in baseline.glob(pattern):
                if file.is_file():
                    dest = package / file.relative_to(baseline)
                    dest.parent.mkdir(exist_ok=True)
                    shutil.copyfile(file, dest)
    record = dict(family=args.family, form=args.form, job=args.job, baseline=args.base,
                  focus=args.focus, preserve=args.keep, baseline_render=previous,
                  references={key: digest(value) for key, value in inputs.items()}, target={})
    (package / "pass.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")
    print(package)


def pin_target(package):
    """Record the target pictures the user approved. From here on the model answers to them."""
    folder = package / "references/target"
    groups = [folder] if (folder / "Front.png").is_file() else sorted(p for p in folder.iterdir() if p.is_dir())
    missing = [str((g / f"{view}.png").relative_to(package)) for g in groups for view in TARGET if not (g / f"{view}.png").is_file()]
    if missing or not groups:
        raise ValueError("Missing target pictures: " + (", ".join(missing) or str(folder)))
    path = package / "pass.json"
    info = json.loads(path.read_text(encoding="utf8"))
    info["target"] = {p.relative_to(package).as_posix(): digest(p) for g in groups for p in sorted(g.glob("*.png"))}
    path.write_text(json.dumps(info, indent=2) + "\n", encoding="utf8")
    print("Pinned", len(info["target"]), "target pictures")


def compare(package):
    from PIL import Image, ImageDraw

    info = json.loads((package / "pass.json").read_text(encoding="utf8"))
    form = name(info["form"])
    folder = package / "validation/comparisons"
    sources = []
    if info["baseline"] != "new":
        base = name(info["baseline"])
        family = ART / name(info["family"])
        for parent in (family / "current" / form, family / "archive/models" / form,
                       family / "archive/models"):
            prior = parent / base / form / "validation/comparisons/Concept.png"
            if prior.is_file() and digest(prior) == info["baseline_render"]:
                sources.append((base, prior))
                break
        else:
            raise ValueError("Pinned baseline render missing or changed")
    reference = one(package / "references/ps1-concept", "*.png")
    sources.extend([("PS1 concept", reference), (info["job"], folder / "Concept.png")])
    with Image.open(reference) as image:
        width, height = image.size
    sheet = Image.new("RGB", (width * len(sources), height + 44), "#172031")
    for i, (label, path) in enumerate(sources):
        with Image.open(path) as image:
            if image.size != (width, height):
                raise ValueError(f"Match the concept canvas before comparison: {path}")
            sheet.paste(image, (i * width, 44))
        ImageDraw.Draw(sheet).text((i * width + 12, 10), label, fill="white", font_size=19)
    sheet.save(folder / ("Revision.png" if info["baseline"] != "new" else "Direct.png"))


def glb_report(path, shaded=False):
    with path.open("rb") as stream:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", stream.read(20))
        if (magic, version, length, kind) != (b"glTF", 2, path.stat().st_size, b"JSON"):
            raise ValueError("Invalid GLB header")
        model = json.loads(stream.read(size))
    for key in ("meshes", "skins", "animations", "materials", "textures", "images"):
        if not model.get(key):
            raise ValueError(f"GLB missing {key}")
    if model.get("cameras") or "KHR_lights_punctual" in model.get("extensions", {}):
        raise ValueError("Remove studio cameras and lights")
    nodes = model.get("nodes", [])
    names = [n.get("name") for n in nodes]
    joints = {j for s in model["skins"] for j in s["joints"] if j < len(nodes)}
    twice = sorted({names[j] for j in joints if names[j] and names.count(names[j]) > 1})
    if shaded and twice:
        raise ValueError("Bone and object share a name, so Godot renames one: " + ", ".join(twice))
    held, queue = set(), [j for s in model["skins"] for j in s["joints"]]
    while nodes and queue:
        node = nodes[queue.pop()]
        queue += node.get("children", [])
        if "mesh" in node and "skin" not in node:
            held.add(node["mesh"])
    for i, mesh in enumerate(model["meshes"]):
        needed = {"POSITION", "NORMAL", "TEXCOORD_0"}
        if i not in held:
            needed |= {"JOINTS_0", "WEIGHTS_0"}
        triangles = 0
        for part in mesh["primitives"]:
            attrs = part["attributes"]
            if part.get("mode", 4) != 4 or not needed <= attrs.keys():
                raise ValueError("Expected textured triangles, skinned or held by a bone")
            if shaded and "COLOR_0" not in attrs:
                raise ValueError(f"No baked shade in {mesh.get('name', 'mesh')}. Export with export_vertex_color=\"ACTIVE\"")
            count = model["accessors"][part.get("indices", attrs["POSITION"])]["count"]
            if count <= 0 or count % 3:
                raise ValueError("Invalid triangle count")
            triangles += count // 3
        print(mesh.get("name", "mesh"), triangles, "triangles")
    print("Joints per skin", [len(s["joints"]) for s in model["skins"]])
    print(len(model["materials"]), "materials,", len(model["animations"]), "clips")


def check(package):
    form = package.name
    required = ["README.md", f"blender/{form}.blend", f"godot/{form}.glb",
                "godot/project.godot", "godot/preview/*.tscn", "blender/textures/*.png",
                "references/construction/*",
                "references/official-art/*.png", "references/ps1-concept/*.png"]
    proofs = ["Clay.png", "Atlases.png", "wireframe/Front.png", "uv-checker/Front.png",
              "turntable/Spin.mp4", "Godot*.png"]
    proofs += [f"a-pose/{view}.png" for view in VIEWS]
    proofs += [f"articulation/{pose}.png" for pose in POSES]
    proofs += [f"comparisons/{view}.png" for view in ("Concept", "Illustration", "Direct", "Triptych")]
    shaded = False  # packages from before the target sheet keep their older inventory
    if (package / "pass.json").exists():
        info = json.loads((package / "pass.json").read_text(encoding="utf8"))
        if info["form"] != form:
            raise ValueError("Wrong form for pass.json")
        for rel, expected in info["references"].items():
            if digest(package / rel) != expected:
                raise ValueError(f"Changed reference {rel}")
        if info["baseline"] != "new":
            proofs.append("comparisons/Revision.png")
        if "target" in info:
            shaded = True
            if not info["target"]:
                raise ValueError("No approved target. Run pin-target once the user has approved the sheet")
            for rel, expected in info["target"].items():
                if digest(package / rel) != expected:
                    raise ValueError(f"Changed target {rel}")
            proofs += [f"locks/{lock}.json" for lock in LOCKS] + [f"Stage-{shot}.png" for shot in STAGE]
            proofs += ["comparisons/Target*.png", "comparisons/TargetHead*.png"]
    elif "candidates" in package.parts:
        raise ValueError("Missing pass.json")
    if not shaded:
        required.append("references/orthographic/*.png")
    required.extend("validation/" + p for p in proofs)
    missing = [p for p in required if not any(f.is_file() and f.stat().st_size for f in package.glob(p))]
    if not (package.parent / ".gdignore").is_file():
        missing.append("../.gdignore")
    if missing:
        raise ValueError("Missing or empty: " + ", ".join(missing))
    glb_report(package / f"godot/{form}.glb", shaded)
    print("Package inventory and GLB structure passed. Review the renders and engine tests separately.")


def promote(package):
    """Move a selected candidate to current and its baseline to the archive. The user decides when."""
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
    moves = []
    if base != "new":
        if digest(numbered[0] / form / "validation/comparisons/Concept.png") != info["baseline_render"]:
            raise ValueError("Pinned baseline render changed")
        moves.append((numbered[0], family / "archive/models" / form / base))
    number = int(base.split("-")[0]) + 1 if base != "new" else 1
    target = family / "current" / form / f"{number:02}-rigged"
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
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("start")
    for arg in ("family", "form", "job"):
        init.add_argument(arg, type=name)
    init.add_argument("--base", required=True, type=name, help="current numbered directory or new")
    for arg in ("focus", "keep"):
        init.add_argument("--" + arg, required=True)
    for arg in ("concept", "official"):
        init.add_argument("--" + arg, type=name, default="v2")
    commands.add_parser("check").add_argument("package", type=Path)
    commands.add_parser("pin-target").add_argument("package", type=Path)
    commands.add_parser("compare").add_argument("package", type=Path)
    commands.add_parser("promote").add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "start":
            start(args)
        elif args.command == "compare":
            compare(args.package.resolve())
        elif args.command == "pin-target":
            pin_target(args.package.resolve())
        elif args.command == "promote":
            promote(args.package.resolve())
        else:
            check(args.package.resolve())
    except (ImportError, OSError, ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
