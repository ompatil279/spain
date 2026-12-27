"""Read-only workstation discovery. Missing optional capabilities are data."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

WIN = os.name == "nt"


def probe(*args):
    if not shutil.which(args[0]):
        return None
    try:
        result = subprocess.run(args, text=True, errors="replace", capture_output=True,
                                timeout=10, stdin=subprocess.DEVNULL)
        if result.returncode == 0:
            return (result.stdout or result.stderr).strip() or None
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def engine():
    exe = "Win64/UnrealEditor.exe" if WIN else "Linux/UnrealEditor"
    roots = list((Path(os.getenv("ProgramFiles", "C:/Program Files")) / "Epic Games").glob("UE_5.*"))
    roots.extend(Path("/opt").glob("UnrealEngine*"))
    if os.getenv("UE_ROOT"):
        roots.insert(0, Path(os.environ["UE_ROOT"]))
    editor = shutil.which("UnrealEditor")
    if editor:
        roots.append(Path(editor).parents[3])
    for root in roots:
        if not (root / "Engine/Binaries" / exe).is_file():
            continue
        try:
            v = json.loads((root / "Engine/Build/Build.version").read_text(encoding="utf-8-sig"))
            if v["MajorVersion"] == 5:
                return f"UE {v['MajorVersion']}.{v['MinorVersion']}.{v['PatchVersion']}"
        except (ValueError, KeyError, OSError, TypeError):
            continue


def inventory():
    result = dict(os=platform.platform(), python=platform.python_version(),
                  cpu=platform.machine(), logical_cpus=os.cpu_count(),
                  free_GiB=round(shutil.disk_usage(".").free / 2**30, 2),
                  ue5=engine(), windows_sdk=os.getenv("WindowsSDKVersion") if WIN else None,
                  ram_GiB=None, gpu=None, vram_MiB=None, postgis=None)
    for key, args in {
        "compiler": ("cl",) if WIN else ("c++", "--version"),
        "blender": ("blender", "--version"), "qgis": ("qgis_process", "--version"),
        "pdal": ("pdal", "--version"), "sumo": ("sumo", "--version"),
        "docker": ("docker", "--version"), "node": ("node", "--version"),
        "git": ("git", "--version"), "git_lfs": ("git-lfs", "version")
    }.items():
        value = probe(*args)
        result[key] = next((s for s in (value or "").splitlines() if any(c.isdigit() for c in s)), None)
    if os.getenv("URBANX_CHECK_DB") == "1":
        result["postgis"] = probe("psql", "-XAtw", "-c", "SELECT postgis_full_version()")
    if WIN:
        ram = probe("powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")
        result["gpu"] = probe("powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_VideoController).Name")
    else:
        try:
            ram = str(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"))
        except (ValueError, OSError, AttributeError):
            ram = None
        devices = probe("lspci") or ""
        result["gpu"] = next((s for s in devices.splitlines() if "VGA" in s or "3D controller" in s), None)
    if ram and ram.isdigit():
        result["ram_GiB"] = round(int(ram) / 2**30, 2)
    gpu = probe("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits")
    if gpu:
        pairs = [line.rsplit(", ", 1) for line in gpu.splitlines()]
        if all(len(p) == 2 and p[1].isdigit() for p in pairs):
            result["gpu"] = [p[0] for p in pairs]
            result["vram_MiB"] = [int(p[1]) for p in pairs]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--require", nargs="+", default=[])
    opts = parser.parse_args()
    data = inventory()
    if opts.json:
        print(json.dumps(data, indent=2))
    else:
        for k, v in data.items():
            print(f"{k:16} {v if v is not None else 'unavailable / unverified'}")
    sys.exit(int(any(data.get(k) is None for k in opts.require)))
