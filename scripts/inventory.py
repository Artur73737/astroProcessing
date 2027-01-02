"""Read-only FITS and SER inventory. One JSON record per file."""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from fits_regions import image_hdu


def ser(p):
    with p.open("rb") as f:
        h = f.read(178)
        if len(h) != 178:
            raise ValueError("Incomplete SER header")
        ident, _cam, k, end, w, y, b, n = struct.unpack_from("<14s7I", h)
        if ident != b"LUCAM-RECORDER":
            raise ValueError("Nonstandard SER signature. Check the capture software")
        colors = {
            0: "mono",
            8: "RGGB",
            9: "GRBG",
            10: "GBRG",
            11: "BGGR",
            16: "CYYM",
            17: "YCMY",
            18: "YMCY",
            19: "MYYC",
            100: "RGB",
            101: "BGR",
        }
        if not (w and y and n and 1 <= b <= 16 and k in colors):
            raise ValueError("Invalid SER dimensions, depth, frame count or ColorID")
        size = 178 + w * y * n * (1 if b <= 8 else 2) * (3 if k in (100, 101) else 1)
        extra = p.stat().st_size - size
        if extra < 0:
            raise ValueError(f"Truncated SER, missing {-extra} bytes")
        out = {
            "signature": ident.decode("ascii", "replace"),
            "width": w,
            "height": y,
            "frames": n,
            "bits": b,
            "color": colors[k],
            "endian_flag": end,
            "utc_ticks": struct.unpack_from("<Q", h, 170)[0],
            "trailer_bytes": extra,
        }
        if extra == 8 * n:
            f.seek(size)
            stamps = np.fromfile(f, "<i8", count=n)
            if n > 1 and stamps[0] > 0 and np.all(np.diff(stamps) > 0):
                out.update(
                    span_s=float(stamps[-1] - stamps[0]) / 1e7,
                    median_fps=1e7 / float(np.median(np.diff(stamps))),
                )
            else:
                out["warning"] = "Missing, duplicate or nonmonotonic timestamps"
        elif extra:
            out["warning"] = "Unexpected trailer. Check timestamps"
        else:
            out["warning"] = "No per-frame timestamps"
        return out


def inventory(p):
    if p.suffix.lower() == ".ser":
        return ser(p)
    with fits.open(p, memmap=False) as ff:
        ff.verify("exception")
        i = ff.index_of(image_hdu(ff))
        h = ff[i].header
        keys = "OBJECT CREATOR INSTRUME IMAGETYP FILTER NAXIS1 NAXIS2 NAXIS3 BITPIX BZERO BSCALE BAYERPAT XBAYROFF YBAYROFF ROWORDER EXPTIME EXPOSURE TOTALEXP LIVETIME STACKCNT GAIN OFFSET CCD-TEMP XBINNING YBINNING DATE-OBS FOCALLEN XPIXSZ"
        out = {k: h[k] for k in keys.split() if k in h}
        out["hdu"] = i
        if ff.fileinfo(i)["datLoc"] + ff.fileinfo(i)["datSpan"] > p.stat().st_size:
            raise ValueError("Truncated FITS or incomplete padding")
        return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--sha256", action="store_true")
    args = ap.parse_args()
    errors = 0
    for root in args.paths:
        files = (
            sorted(
                p
                for p in root.rglob("*")
                if p.is_file()
                and p.suffix.lower() in (".ser", ".fit", ".fits", ".fts", ".fz")
            )
            if root.is_dir()
            else [root]
        )
        if not files:
            print("No supported files in", root, file=sys.stderr)
            errors += 1
        for p in files:
            try:
                row = inventory(p)
                if args.sha256:
                    digest = hashlib.sha256()
                    with p.open("rb") as f:
                        for block in iter(lambda: f.read(2**20), b""):
                            digest.update(block)
                    row["sha256"] = digest.hexdigest()
                print(json.dumps(dict(path=str(p), **row), default=str))
            except (ValueError, OSError, fits.VerifyError, struct.error) as e:
                print(p, str(e), file=sys.stderr)
                errors += 1
    sys.exit(int(bool(errors)))
