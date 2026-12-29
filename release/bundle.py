"""Local review-only archive. No package, captures from users, secrets or raw inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from release.audit import scan, check_name

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "release/acquire.py", "release/inputs.json", "release/audit.py", "release/regression.py",
    "docs/decisions/001-architecture.md", "docs/decisions/004-gis.md",
    "docs/decisions/017-release.md", "docs/decisions/028-performance.md",
    "docs/decisions/029-audit.md", "docs/evidence/29-regression.json",
    "docs/evidence/28-replay.csv", "docs/evidence/16-pairs.json",
    "docs/evidence/24-summary.json", "docs/evidence/25-results.json",
    "docs/evidence/26-planning.json", "docs/evidence/URBANX-Step-26.png",
    "docs/evidence/URBANX-Step-27.png", "docs/evidence/URBANX-Step-28.png",
    "docs/evidence/URBANX-Step-29.png", "simulation/UrbanX/Content/UrbanXData/NOTICE.txt",
    "requirements.txt", "traffic/requirements.txt", "traffic/signal_requirements.txt",
)
README = """# URBANX • Internal review only

Open docs/decisions/029-audit.md for the release decision, limitations, comparisons,
setup, rollback and outstanding issues. The architecture diagram is in
docs/decisions/001-architecture.md. Use the scripts from the matching repository
checkout. The included PNGs are browser captures. The CPU probe is portable.
There is no Windows executable, live game capture, continuous demo or Unreal trace.
Both releases are on hold. Do not distribute as a playable build.
"""


def write(output):
    files = {"README.md": README.encode()}
    for name in FILES:
        path = ROOT/check_name(name)
        if path.is_symlink() or ROOT not in path.resolve().parents:
            raise ValueError("linked input")
        scan(path)
        files[name] = path.read_bytes()
    hashes = {k: sha256(v).hexdigest() for k,v in files.items()}
    files["SHA256.json"] = (json.dumps(hashes, sort_keys=True, indent=2)+"\n").encode()
    with ZipFile(output, "x") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    verify(output)


def verify(path):
    with ZipFile(path) as z:
        names = z.namelist()
        expected = {*FILES, "README.md", "SHA256.json"}
        if set(names) != expected or len(names) != len(expected):
            raise ValueError("unexpected archive members")
        hashes = json.loads(z.read("SHA256.json"))
        if hashes != {k: sha256(z.read(k)).hexdigest() for k in expected-{"SHA256.json"}}:
            raise ValueError("checksum mismatch")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    (verify if args.verify else write)(args.output)
    print(sha256(args.output.read_bytes()).hexdigest(), args.output.name)
