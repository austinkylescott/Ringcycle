"""Open a .blend in a Blender window that the Blender MCP server can reach.

  python scripts/blender_live.py open FILE [--port 9876]
  python scripts/blender_live.py status [--port 9876]

The add-on's port runs any Python it is sent, without a password. So it is opened for this window only,
on localhost, and closes with the window. Models in current and archive are refused.
"""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
START = """import bpy
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.addons['bl_ext.user_default.mcp'].preferences.port = {port}
bpy.app.timers.register(lambda: bpy.ops.blmcp.server_start('EXEC_DEFAULT') and None, first_interval=1)"""


def listening(port):
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def blender():
    found = os.environ.get("BLENDER_PATH") or shutil.which("blender")
    if found:
        return found
    installs = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Blender Foundation"
    versions = [p for p in installs.glob("Blender */blender.exe")]
    if not versions:
        raise ValueError("Blender not found. Set BLENDER_PATH")
    return str(max(versions, key=lambda p: [int(n) for n in p.parent.name.split()[1].split(".")]))


def editable(file):
    file = file.resolve()
    if not file.is_file():
        raise ValueError(f"Missing {file}")
    art = ROOT / "art"
    if art in file.parents and not {"candidates", "bases"} & set(file.relative_to(art).parts[:2]):
        raise ValueError(f"Not a candidate: {file}. Current and archived models stay untouched, so open a copy")
    return file


def launch(file, port):
    if listening(port):
        raise ValueError(f"Port {port} is taken, probably by another Blender. Use that window or another --port")
    process = subprocess.Popen([blender(), "--online-mode", str(file), "--python-expr", START.format(port=port)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
    for _ in range(60):
        if listening(port):
            print(f"Blender {process.pid} is listening on {port} with {file}")
            return
        if process.poll() is not None:
            break
        time.sleep(.5)
    raise ValueError("Blender opened no port. Check that the MCP add-on is enabled, see docs/agents/blender-live.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("open")
    one.add_argument("file", type=Path)
    two = commands.add_parser("status")
    for sub in (one, two):
        sub.add_argument("--port", type=int, default=9876)
    args = parser.parse_args()
    try:
        if args.command == "open":
            launch(editable(args.file), args.port)
        else:
            print("listening" if listening(args.port) else "closed")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
