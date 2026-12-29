"""Check a Pilot.ps1 directory and detached inventory without running the game."""
import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import re
import subprocess

DENIED = {".pem", ".key", ".p12", ".pfx", ".jks", ".kdbx", ".env", ".laz", ".las",
          ".osm", ".pbf", ".gpkg", ".npz", ".blend", ".psd", ".fbx", ".sqlite", ".db"}
SECRET = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
                    rb"\b(?:gh[pousr]_[a-zA-Z0-9]{36}|AKIA[A-Z0-9]{16})\b|"
                    rb"(?im:^[ \t]*(?:AEMET_API_KEY|DB_PASSWORD|OPERATOR_TOKEN|VIEWER_TOKEN)"
                    rb"[ \t]*=[ \t]*[A-Za-z0-9_+/=-]{16,})")


def check_name(raw):
    name = raw.replace("\\", "/")
    parts = name.casefold().split("/")
    if (any(p in ("", ".", "..", ".git", "secrets", "private") or p.startswith(".env")
            or p.endswith((" ", ".")) or ":" in p for p in parts)
            or Path(parts[-1]).suffix in DENIED):
        raise ValueError("unsafe or restricted path")
    return name


def scan(path):
    # Only report the path. Never log the matched bytes.
    with path.open("rb") as stream:
        tail = b""
        while block := stream.read(1024*1024):
            chunk = tail + block
            if SECRET.search(chunk):
                raise ValueError(f"credential marker in {path.name}")
            tail = chunk[-256:]


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def tracked(root):
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")[:-1]
    for name in names:
        path = root/check_name(name)
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing or linked source")
        scan(path)
    return len(names)


def inventory(folder, listing, revision):
    if folder.is_symlink() or listing.is_symlink() or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("invalid package or revision")
    expected = {}
    with listing.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["File", "SHA256"]:
            raise ValueError("unexpected inventory columns")
        for row in rows:
            name = check_name(row["File"]).casefold()
            if name in expected or not re.fullmatch("[0-9a-fA-F]{64}", row["SHA256"]):
                raise ValueError("ambiguous inventory")
            expected[name] = row["SHA256"].lower()
    actual = {}
    for path in folder.rglob("*"):
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError("links forbidden")
        if path.is_dir():
            continue
        name = check_name(path.relative_to(folder).as_posix()).casefold()
        if name in actual or not path.is_file():
            raise ValueError("duplicate or special file")
        scan(path)
        actual[name] = checksum(path)
    if actual != expected:
        raise ValueError("missing, changed or unlisted files")
    if (folder/"SOURCE_REVISION.txt").read_text(encoding="utf-8-sig").strip() != revision:
        raise ValueError("revision mismatch")
    if not any(k.split("/")[-1] == "urbanx.exe" for k in actual):
        raise ValueError("missing launcher")
    notice = (folder/"NOTICE.txt").read_text(encoding="utf-8-sig")
    if not all(word in notice for word in ("OpenStreetMap", "ODbL", "ICGC", "CC BY 4.0")):
        raise ValueError("incomplete attribution")
    return dict(files=len(actual), revision=revision, inventory="matched", distribution="HOLD")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--package", type=Path)
    cli.add_argument("--revision")
    args = cli.parse_args()
    if args.package:
        if not args.revision:
            cli.error("use the trusted build revision")
        print(json.dumps(inventory(args.package, Path(str(args.package)+".sha256.csv"), args.revision)))
    else:
        print(tracked(Path(__file__).resolve().parents[1]), "tracked files screened")
