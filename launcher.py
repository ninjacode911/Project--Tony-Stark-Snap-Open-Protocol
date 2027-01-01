"""Program launcher — opens all configured applications."""

import os
import json
import subprocess
from pathlib import Path
from dataclasses import dataclass


CONFIG_PATH = Path(__file__).parent / "config.json"


@dataclass
class Program:
    name: str
    path: str


def load_programs(config_path: Path = CONFIG_PATH) -> list[Program]:
    """Load program list from config.json."""
    with open(config_path, encoding="utf-8") as f:
        data = json.load(f)
    return [Program(name=p["name"], path=p["path"]) for p in data["programs"]]


def _launch_one(program: Program) -> str:
    """Launch a single program. Returns a status message.

    Shortcuts (.lnk) are opened through the Windows shell via os.startfile,
    which resolves the shortcut's target, arguments, and working directory —
    CreateProcess (subprocess) cannot run a .lnk directly. Plain executables
    are launched as detached processes so they keep running after the
    listener shuts down.
    """
    target = Path(program.path)
    if not target.exists():
        return f"  [SKIP] {program.name} — not found at {program.path}"

    try:
        if target.suffix.lower() == ".lnk":
            # A cloud-synced stub (OneDrive Files On-Demand) passes exists()
            # while holding no local content. If the sync client is down the
            # shell resolves it to an empty target and launches nothing, with
            # no error. Reading a byte first turns that into a real failure.
            with open(target, "rb") as f:
                f.read(1)
            os.startfile(str(target))
        else:
            subprocess.Popen(
                [str(target)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.DETACHED_PROCESS,
            )
        return f"  [OK]   {program.name}"
    except OSError as e:
        return f"  [FAIL] {program.name} — {e}"


def launch_all(programs: list[Program] | None = None) -> list[str]:
    """Launch all configured programs. Returns list of status messages."""
    if programs is None:
        programs = load_programs()
    return [_launch_one(prog) for prog in programs]
