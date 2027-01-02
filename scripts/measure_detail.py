"""Measure isolated star widths and group agreement in matched FITS."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from fits_regions import cli, image_hdu, orientation, region


def read_patch(path, order, box, saturation=None):
    with fits.open(path, memmap=True) as images:
        hdu = image_hdu(images)
        pixels = region(hdu, orientation(hdu.header, order), *box)
        limit = saturation if saturation is not None else hdu.header.get("SATURATE")
    if limit is not None and np.max(pixels) >= float(limit):
        raise ValueError(
            "Star reaches the saturation threshold in at least one channel"
        )
    return pixels.mean(axis=0) if pixels.ndim == 3 else pixels


def star_metrics(patch):
    """Estimate FWHM from second moments, assuming an isolated Gaussian-like core."""
    size = patch.shape[0]
    yy, xx = np.indices(patch.shape)
    center = size // 2
    distance = np.hypot(xx - center, yy - center)
    sky = patch[distance >= center * 0.8]
    signal = patch - np.median(sky)
    noise = 1.4826 * np.median(abs(sky - np.median(sky)))
    if signal.max() <= max(10 * noise, 0):
        raise ValueError("Star peak is below ten times the annular sky noise")
    peak_y, peak_x = np.unravel_index(signal.argmax(), signal.shape)
    if np.hypot(peak_x - center, peak_y - center) > center / 3:
        raise ValueError("Star is too far from the supplied center")
    core = patch[peak_y - 1 : peak_y + 2, peak_x - 1 : peak_x + 2]
    if np.count_nonzero(core == patch.max()) >= 3:
        raise ValueError("Star has a flat-topped core, likely saturation")
    weights = np.where(
        (distance < center * 0.75) & (signal > 0.04 * signal.max()), signal, 0
    )
    total = weights.sum()
    cx, cy = [(coord * weights).sum() / total for coord in (xx, yy)]
    dx, dy = xx - cx, yy - cy
    vx, vy, cov = [
        (moment * weights).sum() / total for moment in (dx**2, dy**2, dx * dy)
    ]
    axes = np.linalg.eigvalsh([[vx, cov], [cov, vy]])
    if axes.min() <= 0:
        raise ValueError("Star profile is unresolved or invalid")
    return {
        "offset_x": cx - center,
        "offset_y": cy - center,
        "minor_fwhm_px": float(2.35482 * np.sqrt(axes[0])),
        "major_fwhm_px": float(2.35482 * np.sqrt(axes[1])),
        "peak": float(patch.max()),
    }


def group_metrics(a, b, sigma):
    if np.array_equal(a, b):
        raise ValueError(
            "Identical ROI pixels cannot establish independent group agreement"
        )
    if min(a.shape) < 48:
        raise ValueError("Group ROI must be at least 48x48")
    window = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_64F)
    # Use even FFT sizes to avoid an OpenCV half-pixel origin bias on odd grids.
    height, width = (2 * cv2.getOptimalDFTSize((n + 1) // 2) for n in a.shape)
    pad = ((0, height - a.shape[0]), (0, width - a.shape[1]))
    offset, response = cv2.phaseCorrelate(
        np.pad((a - a.mean()) * window, pad),
        np.pad((b - b.mean()) * window, pad),
    )
    if sigma <= 0 or min(a.shape) < 12 * sigma + 16:
        raise ValueError("Choose positive sigma and a larger ROI")
    edge = int(np.ceil(3 * sigma))
    kernel = 2 * edge + 1
    bands = [
        (z - cv2.GaussianBlur(z, (kernel, kernel), sigma))[edge:-edge, edge:-edge]
        for z in (a, b)
    ]
    if not all(z.std() > 0 for z in bands):
        raise ValueError("Group measurements require nonconstant structure")
    diff = (bands[0] - bands[1]) / 2
    return {
        "shift_x_px": offset[0],
        "shift_y_px": offset[1],
        "phase_response": response,
        "structure_correlation": float(np.corrcoef(*(z.ravel() for z in bands))[0, 1]),
        "half_difference_mad": float(1.4826 * np.median(abs(diff - np.median(diff)))),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stars", "groups"])
    parser.add_argument("images", nargs="+")
    parser.add_argument("--order", choices=["TOP-DOWN", "BOTTOM-UP"])
    parser.add_argument(
        "--star",
        type=lambda s: tuple(map(int, s.split(","))),
        action="append",
        metavar="X,Y",
    )
    parser.add_argument("--radius", type=int, default=10)
    parser.add_argument("--roi", nargs=4, type=int)
    parser.add_argument("--sigma", type=float, default=3)
    parser.add_argument(
        "--saturation",
        type=float,
        help="Reject a star ROI at or above this limit in FITS units",
    )
    args = parser.parse_args()
    if args.mode == "stars":
        if not args.star or args.radius < 4:
            parser.error(
                "Provide isolated, unsaturated stars using --star X,Y and radius >= 4"
            )
        radius = args.radius
        for path in args.images:
            for x, y in args.star:
                result = star_metrics(
                    read_patch(
                        path,
                        args.order,
                        (x - radius, y - radius, 2 * radius + 1, 2 * radius + 1),
                        args.saturation,
                    )
                )
                print(json.dumps({"image": path, "x": x, "y": y, **result}))
    else:
        if len(args.images) != 2 or not args.roi:
            parser.error(
                "Provide two independent, photometrically matched stacks and --roi X Y W H"
            )
        if Path(args.images[0]).samefile(args.images[1]):
            parser.error("Provide two different stack files")
        a, b = [read_patch(p, args.order, args.roi) for p in args.images]
        print(json.dumps(group_metrics(a, b, args.sigma)))


if __name__ == "__main__":
    cli(main)
