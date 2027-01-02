"""Manage revisions and verify or export paired or single FITS images."""

import argparse
import re
import struct
import zlib
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from fits_regions import cli, image_hdu, orientation


def require(test, message):
    if not test:
        raise ValueError(message)


def verify_png(data, expected):
    require(
        data[:8] == b"\x89PNG\r\n\x1a\n"
        and data[24:26] == bytes([16, 0 if expected.ndim == 2 else 2]),
        "Unexpected PNG16 format",
    )
    pos = 8
    stream = bytearray()
    while pos < len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        stop = pos + 8 + size
        require(
            stop + 4 <= len(data)
            and zlib.crc32(data[pos + 4 : stop])
            == struct.unpack_from(">I", data, stop)[0],
            "Corrupt PNG chunk",
        )
        if kind == b"IDAT":
            stream.extend(data[pos + 8 : stop])
        pos = stop + 4
        if kind == b"IEND":
            break
    require(
        kind == b"IEND" and pos == len(data) and len(stream) >= 11, "Incomplete PNG"
    )
    pos = 2
    while True:
        flags, n, inv = struct.unpack_from("<BHH", stream, pos)
        require(
            flags & 6 == 0 and n + inv == 65535, "Compressed or invalid DEFLATE block"
        )
        pos += 5 + n
        if flags & 1:
            break
    require(pos == len(stream) - 4, "Invalid DEFLATE length")
    decoded = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    require(
        decoded is not None
        and decoded.dtype == np.uint16
        and np.array_equal(decoded, expected),
        "PNG pixels differ from FITS",
    )


def reserve(root):
    require(root.is_dir(), "Subject directory does not exist")
    dirs = [root / n for n in ("out", "temp", "script")]
    for d in dirs:
        d.mkdir(exist_ok=True)
        require(d.resolve().parent == root, "Path leaves the subject directory")
    ids = [
        int(p.name[1:])
        for d in dirs
        for p in d.iterdir()
        if re.fullmatch(r"v[0-9]+", p.name)
    ]
    name = "v" + str(max(ids, default=0) + 1)
    for d in dirs:
        (d / name).mkdir()
    print(dirs[0] / name)


def require_distinct(paths, display):
    with (
        fits.open(paths[0][0], memmap=True) as first,
        fits.open(paths[1][0], memmap=True) as second,
    ):
        left, right = image_hdu(first).data, image_hdu(second).data
        changed = 0
        if left.ndim == 2:
            left = left[None]
        if right.ndim == 2:
            right = right[None]
        if paths[0][1] == "BOTTOM-UP":
            left = left[:, ::-1, :]
        if paths[1][1] == "BOTTOM-UP":
            right = right[:, ::-1, :]
        for start in range(0, left.shape[1], 64):
            a = left[:, start : start + 64, :]
            b = right[:, start : start + 64, :]
            if display:
                a = np.rint(a.astype("float64") * 65535)
                b = np.rint(b.astype("float64") * 65535)
            changed += np.count_nonzero(np.any(a != b, axis=0))
            if changed >= 9:
                return
    raise ValueError(
        (
            "Stellar and starless pixels are identical"
            if changed == 0
            else f"Insufficient pair difference: {changed} spatial pixels changed, expected at least 9"
        )
        + (" after PNG16 quantization" if display else "")
    )


def pair(folder, export, single=None, fallback=None):
    require(
        folder.parent.name == "out" and re.fullmatch(r"v[1-9][0-9]*", folder.name),
        "Specify out/vN",
    )
    frames = []
    sources = []
    geometry = None
    suffixes = ("_with_stars.fits", "_starless.fits")
    legacy_suffixes = ("_con_stelle.fits", "_senza_stelle.fits")
    if not single:
        modern = any(any(folder.glob("*" + suffix)) for suffix in suffixes)
        legacy = any(any(folder.glob("*" + suffix)) for suffix in legacy_suffixes)
        require(not (modern and legacy), "Mixed naming conventions in revision")
        if legacy:
            suffixes = legacy_suffixes
    for suffix in (single.name,) if single else suffixes:
        paths = [single] if single else list(folder.glob("*" + suffix))
        require(len(paths) == 1, "Expected exactly one FITS " + suffix)
        p = paths[0]
        require(p.resolve().parent == folder, "FITS path leaves the revision directory")
        with fits.open(p, memmap=True) as hdus:
            hdu = image_hdu(hdus)
            d, h = hdu.data, hdu.header
        if d.ndim == 2:
            d = d[None]
        require(
            d.ndim == 3 and d.shape[0] in (1, 3) and h["BITPIX"] == -32,
            "Expected float32 FITS with the required channel count",
        )
        require(
            np.isfinite(d.min()) and np.isfinite(d.max()), "Expected finite FITS pixels"
        )
        if export:
            require(
                d.min() >= 0 and d.max() <= 1,
                "PNG delivery requires values in [0,1]. Use check for signed linear FITS.",
            )
        order = orientation(h, fallback)
        key = (p.name[: -len(suffix)], d.shape)
        require(
            geometry is None or geometry == key, "Pair geometry or target name differs"
        )
        geometry = key
        sources.append((p, order))
        print(
            p.name,
            d.shape,
            order,
            "min/max",
            d.min(),
            d.max(),
            "samples at 0 or 1",
            np.count_nonzero((d == 0) | (d == 1)),
        )
        if export:
            target = p.with_suffix(".png")
            require(
                not target.is_symlink() and target.resolve().parent == folder,
                "Output path leaves the revision directory",
            )
            if order == "BOTTOM-UP":
                d = d[:, ::-1, :]
            bgr = np.rint(d[::-1].transpose(1, 2, 0).astype("float64") * 65535).astype(
                "uint16"
            )
            if d.shape[0] == 1:
                bgr = bgr[:, :, 0]
            if target.exists():
                verify_png(target.read_bytes(), bgr)
                print("Verified existing", target)
            elif export == "verify":
                raise ValueError("Missing " + str(target))
            else:
                frames.append((target, p, order))
    if not single:
        require_distinct(sources, bool(export))
    created = []
    try:
        for target, source, order in frames:
            with fits.open(source, memmap=True) as hdus:
                pixels = image_hdu(hdus).data
            if pixels.ndim == 2:
                pixels = pixels[None]
            if order == "BOTTOM-UP":
                pixels = pixels[:, ::-1, :]
            bgr = np.rint(
                pixels[::-1].transpose(1, 2, 0).astype("float64") * 65535
            ).astype("uint16")
            if pixels.shape[0] == 1:
                bgr = bgr[:, :, 0]
            ok, buf = cv2.imencode(".png", bgr, [cv2.IMWRITE_PNG_COMPRESSION, 0])
            require(ok, "PNG encoding failed")
            with target.open("xb") as f:
                created.append(target)
                f.write(buf.tobytes())
            data = target.read_bytes()
            verify_png(data, bgr)
            print("Verified", target)
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["new", "check", "verify", "export"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--approved", action="store_true")
    parser.add_argument(
        "--single",
        action="store_true",
        help="Use a single lunar or planetary FITS in out/vN",
    )
    parser.add_argument(
        "--order",
        choices=["TOP-DOWN", "BOTTOM-UP"],
        help="Use only when ROWORDER is absent and orientation is verified",
    )
    args = parser.parse_args()
    if args.action == "export" and not args.approved:
        parser.error("Export requires explicit approval")
    root = args.path.resolve()
    if args.single:
        require(
            args.action != "new"
            and root.is_file()
            and root.suffix.lower() in (".fit", ".fits", ".fts"),
            "Specify the single FITS file",
        )
        require(
            not root.stem.lower().endswith(
                ("_con_stelle", "_senza_stelle", "_with_stars", "_starless")
            ),
            "Verify both images for stellar fields",
        )
        pair(
            root.parent,
            False if args.action == "check" else args.action,
            root,
            args.order,
        )
    elif args.action == "new":
        reserve(root)
    else:
        pair(
            root, False if args.action == "check" else args.action, fallback=args.order
        )


if __name__ == "__main__":
    cli(main)
