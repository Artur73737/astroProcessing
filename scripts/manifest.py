"""Create or verify a SHA-256 manifest with paths relative to its directory."""

import argparse
import hashlib
import re
from pathlib import Path

from fits_regions import cli


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create", "verify"])
    parser.add_argument("manifest", type=Path)
    parser.add_argument(
        "files", nargs="*", type=Path, help="Paths relative to the manifest"
    )
    args = parser.parse_args()
    base = args.manifest.absolute().parent
    if args.action == "create":
        if not args.files:
            parser.error("Provide the files to include")
        lines = []
        for relative in args.files:
            name = relative.as_posix()
            if relative.is_absolute() or "\n" in name or "\r" in name:
                raise ValueError(f"Expected a relative single-line path: {name}")
            lines.append(f"{checksum(base / relative)}  {name}\n")
        with args.manifest.open("x", encoding="utf-8") as output:
            output.writelines(lines)
        return
    if args.files:
        parser.error("verify reads paths from the manifest")
    entries = args.manifest.read_text(encoding="utf-8-sig").splitlines()
    if not entries:
        raise ValueError("Empty manifest")
    for number, line in enumerate(entries, 1):
        expected, separator, name = line.partition("  ")
        if (
            not separator
            or not name
            or Path(name).is_absolute()
            or not re.fullmatch(r"[a-fA-F0-9]{64}", expected)
        ):
            raise ValueError(f"Invalid manifest entry on line {number}")
        if checksum(base / name) != expected.lower():
            raise ValueError(f"SHA-256 mismatch: {name}")
    print(f"Verified {len(entries)} entries")


if __name__ == "__main__":
    cli(main)
