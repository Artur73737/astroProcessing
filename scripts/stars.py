"""Extract a signed stellar layer and render a matched FITS pair."""

import argparse
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from fits_regions import cli, image_hdu, orientation


def read(path, fallback):
    with fits.open(path, memmap=True) as hdus:
        hdu = image_hdu(hdus)
        data = np.asarray(hdu.data, dtype=np.float32)
        header = hdu.header.copy()
    order = orientation(header, fallback)
    if data.ndim != 2 and (data.ndim != 3 or data.shape[0] != 3):
        raise ValueError("Expected mono or RGB FITS")
    if not np.isfinite(data).all():
        raise ValueError("Expected finite FITS samples")
    header["ROWORDER"] = "TOP-DOWN"
    return (data[..., ::-1, :] if order == "BOTTOM-UP" else data), header


def check_registration(sharp, starless, *, allow_inconclusive=False):
    """Reject clear global translations using diffuse structures common to the layers."""

    def inconclusive(reason):
        message = f"Inconclusive alignment: {reason}"
        if not allow_inconclusive:
            raise ValueError(
                message
                + ". Verify local landmarks before using --allow-inconclusive-alignment."
            )
        return "WARNING: " + message + ". Caller accepted the manual verification."

    height, width = sharp.shape[-2:]
    if min(height, width) < 64:
        return inconclusive("grid is smaller than 64 pixels")
    bands = []
    for image in (sharp, starless):
        light = image.mean(axis=0) if image.ndim == 3 else image
        low, high = np.percentile(light, (5, 95))
        light = np.clip(light, low, high).astype("float64")
        bands.append(
            cv2.GaussianBlur(light, (0, 0), 2) - cv2.GaussianBlur(light, (0, 0), 12)
        )
    if any(band.std() == 0 for band in bands):
        return inconclusive("no measurable common contrast")
    window = cv2.createHanningWindow((width, height), cv2.CV_64F)
    ph, pw = (2 * cv2.getOptimalDFTSize((n + 1) // 2) for n in (height, width))
    pad = ((0, ph - height), (0, pw - width))
    (dx, dy), response = cv2.phaseCorrelate(
        *(np.pad(band * window, pad) for band in bands)
    )
    if response >= 0.45 and np.hypot(dx, dy) > 0.85:
        raise ValueError(
            f"Stellar split inputs appear misregistered ({dx:.2f}, {dy:.2f} px). Align the layers before subtraction."
        )
    if not np.isfinite([dx, dy, response]).all() or response < 0.45:
        return inconclusive(
            f"estimated shift {dx:.3f}, {dy:.3f} px, phase response {response:.3f}"
        )
    return f"Alignment proxy: {dx:.3f}, {dy:.3f} px, phase response {response:.3f}. Inspect local star profiles."


def tone(data, softness, sky):
    """Apply one global asinh curve with a soft toe and continuous shoulder."""
    signal = np.arcsinh(data / softness)
    display = sky + (1 - sky) * 0.26 * np.maximum(signal, 0)
    display = np.where(signal < 0, sky * np.exp(np.minimum(signal, 0)), display)
    return np.where(
        display > 0.75, 0.75 + 0.245 * np.tanh((display - 0.75) / 0.245), display
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["extract", "render"])
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument(
        "output", type=Path, help="Layer filename for extract, filename stem for render"
    )
    parser.add_argument("--order", choices=["TOP-DOWN", "BOTTOM-UP"])
    parser.add_argument("--softness", type=float, default=0.005)
    parser.add_argument("--sky", type=float, default=0.075)
    parser.add_argument(
        "--black", type=float, default=0.0, help="Linear level mapped to the sky point"
    )
    parser.add_argument(
        "--allow-inconclusive-alignment",
        action="store_true",
        help="Extract only after independently checking local landmarks",
    )
    args = parser.parse_args()
    if args.allow_inconclusive_alignment and args.action != "extract":
        parser.error("--allow-inconclusive-alignment applies only to extract")
    a, hdr = read(args.first, args.order)
    b, other = read(args.second, args.order)
    for key in ("OBJECT", "FILTER"):
        if hdr.get(key) and other.get(key) and hdr[key] != other[key]:
            raise ValueError(f"Input {key} metadata disagree")
    if a.shape != b.shape:
        raise ValueError("Inputs must share their pixel grid and channel layout")
    # Output arrays are in display order. Carry provenance without copying an
    # astrometric solution that may use a different pixel orientation.
    hdr = fits.Header(
        {
            key: hdr[key]
            for key in ("OBJECT", "FILTER", "EXPTIME", "LIVETIME", "ROWORDER")
            if key in hdr
        }
    )
    if args.action == "extract":
        print(
            check_registration(
                a, b, allow_inconclusive=args.allow_inconclusive_alignment
            )
        )
        data = a - b
        hdr.add_history(
            "Signed stellar layer = sharpened linear - pre-denoise starless linear"
        )
        fits.writeto(args.output, data, hdr)
        print(f"Layer range {data.min():.7g} to {data.max():.7g}")
        return
    if (
        not np.isfinite([args.softness, args.sky, args.black]).all()
        or args.softness <= 0
        or not 0 < args.sky < 0.75
    ):
        raise ValueError("Use finite settings, softness > 0 and 0 < sky < 0.75")
    outputs = [
        args.output.with_name(args.output.name + suffix)
        for suffix in ("_with_stars.fits", "_starless.fits")
    ]
    if any(p.exists() or p.is_symlink() for p in outputs):
        raise ValueError("Both output filenames must be unused")
    hdr.add_history(
        f"Matched asinh stretch, black={args.black}, softness={args.softness}, sky={args.sky}"
    )
    if not np.isfinite(a + b).all():
        raise ValueError("Linear addition overflows")
    created = []
    try:
        for path, data in zip(outputs, (a + b, a), strict=True):
            with path.open("xb"):
                created.append(path)
            fits.writeto(
                path,
                tone(data - args.black, args.softness, args.sky).astype("float32"),
                hdr,
                overwrite=True,
            )
    except Exception:
        for path in created:
            path.unlink()
        raise


if __name__ == "__main__":
    cli(main)
