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


def luminance(image):
    return image.mean(axis=0) if image.ndim == 3 else image


def compare_common_signal(sharp, starless, search_radius=24):
    """Compare small translations using a trimmed residual in the same linear units."""
    a, b = luminance(sharp), luminance(starless)
    limit = min(search_radius, (min(a.shape) - 24) // 2)
    limit -= limit % 2
    margin = limit + 2
    y = np.arange(margin, a.shape[0] - margin, max(1, a.shape[0] // 128))
    x = np.arange(margin, a.shape[1] - margin, max(1, a.shape[1] // 128))
    ref = b[np.ix_(y, x)].astype("float64")
    contrast = float(np.percentile(ref, 95) - np.percentile(ref, 5))
    if contrast <= 64 * np.finfo("float32").eps * max(float(np.max(abs(ref))), 1e-12):
        return None
    keep = int(0.85 * ref.size)

    def score(dx, dy):
        difference = a[np.ix_(y + dy, x + dx)] - ref
        residual = np.abs(difference - np.median(difference)).ravel()
        return float(np.partition(residual, keep - 1)[:keep].mean())

    coarse = range(-limit, limit + 1, 2)
    scores = {(dx, dy): score(dx, dy) for dy in coarse for dx in coarse}
    for cx, cy in sorted(scores, key=scores.get)[:3]:
        for dx in range(max(-limit, cx - 1), min(limit, cx + 1) + 1):
            for dy in range(max(-limit, cy - 1), min(limit, cy + 1) + 1):
                if (dx, dy) not in scores:
                    scores[dx, dy] = score(dx, dy)
    ranked = sorted(scores, key=scores.get)
    best, second = ranked[:2]
    error = scores[best]
    scale = max(contrast, 1e-20)
    if error > 0.075 * scale or scores[second] - error <= max(
        0.0001 * scale, 0.12 * error
    ):
        return None
    if max(map(abs, best)) == limit:
        raise ValueError(
            f"Common-signal comparison finds displacement at the search boundary: {best} px"
        )
    return best


def verify_phase_candidate(sharp, starless, dx, dy):
    """Check a phase-suggested displacement against zero on identical overlap."""
    a, b = luminance(sharp), luminance(starless)
    height, width = a.shape
    # OpenCV reports the shift from sharp to starless; sample sharp in reverse.
    cx, cy = -round(dx), -round(dy)
    if max(abs(cx), abs(cy)) < 1:
        return None
    offsets = [(cx + u, cy + v) for u in (-1, 0, 1) for v in (-1, 0, 1)]
    x0 = max(0, -min(x for x, _ in offsets))
    y0 = max(0, -min(y for _, y in offsets))
    x1 = width - max(0, max(x for x, _ in offsets))
    y1 = height - max(0, max(y for _, y in offsets))
    if min(x1 - x0, y1 - y0) < 24:
        return None
    y = np.arange(y0, y1, max(1, (y1 - y0) // 128))
    x = np.arange(x0, x1, max(1, (x1 - x0) // 128))
    ref = b[np.ix_(y, x)].astype("float64")
    contrast = float(np.percentile(ref, 95) - np.percentile(ref, 5))
    numerical_floor = 64 * np.finfo("float32").eps * max(float(np.max(abs(ref))), 1e-12)
    if contrast <= numerical_floor:
        return None
    keep = int(0.85 * ref.size)

    def score(sx, sy):
        difference = a[np.ix_(y + sy, x + sx)] - ref
        residual = np.abs(difference - np.median(difference)).ravel()
        return float(np.partition(residual, keep - 1)[:keep].mean())

    zero = score(0, 0)
    candidate = min(offsets, key=lambda offset: score(*offset))
    shifted = score(*candidate)
    # Require both a relative improvement and one above the numeric/scene floor.
    if zero - shifted > max(0.35 * zero, 0.001 * contrast, numerical_floor):
        return candidate
    return None


def landmark_centroid(image, x, y, radius):
    image = luminance(image)
    if (
        x - radius < 0
        or y - radius < 0
        or x + radius >= image.shape[1]
        or y + radius >= image.shape[0]
    ):
        raise ValueError("Landmark lies too close to the image edge")
    yy, xx = np.mgrid[-radius : radius + 1, -radius : radius + 1]
    distance = np.hypot(xx, yy)
    crop = image[y - radius : y + radius + 1, x - radius : x + radius + 1].astype(float)
    ring = crop[distance >= 0.8 * radius]
    base = np.median(ring)
    noise = 1.4826 * np.median(abs(ring - base))
    weights = np.where(distance < 0.72 * radius, np.maximum(crop - base, 0), 0)
    if weights.max() <= max(6 * noise, 0):
        raise ValueError(
            "Landmark lacks a compact bright feature above its local background"
        )
    offset = np.array([(weights * xx).sum(), (weights * yy).sum()]) / weights.sum()
    if np.linalg.norm(offset) > radius / 2:
        raise ValueError("Landmark centroid lies too far from the supplied coordinate")
    return offset


def check_landmarks(sharp, starless, points, radius):
    if len(points) < 3 or any(
        np.hypot(x - u, y - v) <= 2 * radius
        for i, (x, y) in enumerate(points)
        for u, v in points[:i]
    ):
        raise ValueError("Use at least three nonoverlapping common landmarks")
    shifts = [
        landmark_centroid(sharp, x, y, radius)
        - landmark_centroid(starless, x, y, radius)
        for x, y in points
    ]
    worst = max(np.linalg.norm(s) for s in shifts)
    if worst > 0.85:
        raise ValueError(
            f"Landmarks disagree by up to {worst:.2f} px. Align the layers before subtraction."
        )
    return f"{len(points)} common landmarks agree within {worst:.3f} px"


def parse_landmark(value):
    try:
        x, y = map(int, value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected landmark coordinates X,Y") from exc
    return x, y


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

    def fallback(reason):
        shift = compare_common_signal(sharp, starless)
        if shift is None and min(height, width) >= 128:
            shift = compare_common_signal(sharp, starless, search_radius=48)
        if shift is None:
            return inconclusive(reason)
        if shift != (0, 0):
            raise ValueError(
                f"Common-signal comparison finds a displacement of {shift} px. Align before subtraction."
            )
        return "Common-signal comparison favors zero-pixel displacement. Inspect local star profiles."

    if any(band.std() == 0 for band in bands):
        return fallback("no measurable common contrast")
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
    if np.isfinite([dx, dy, response]).all() and response < 0.45:
        candidate = verify_phase_candidate(sharp, starless, dx, dy)
        if candidate is not None:
            raise ValueError(
                f"A displacement near the phase candidate ({candidate} px) reduces the common-signal residual. Align before subtraction."
            )
    if not np.isfinite([dx, dy, response]).all() or response < 0.45:
        return fallback(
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
    parser.add_argument(
        "--landmark",
        type=parse_landmark,
        action="append",
        default=[],
        help="Zero-based X,Y of a compact feature present in both inputs, repeat three times",
    )
    parser.add_argument("--landmark-radius", type=int, default=8)
    args = parser.parse_args()
    if args.landmark and (args.action != "extract" or args.landmark_radius < 4):
        parser.error("Landmarks require extract and a radius of at least four pixels")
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
        if args.landmark:
            print(check_landmarks(a, b, args.landmark, args.landmark_radius))
        else:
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
