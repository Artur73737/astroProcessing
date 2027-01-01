"""Measure empirical aperture-sum noise in a source-free FITS region."""
import argparse
import json

import numpy as np
from astropy.io import fits


def measure(image, radii, x, y, width, height):
    if min(x, y) < 0 or min(width, height) < 1:
        raise ValueError("Invalid sky region")
    if x + width > image.shape[1] or y + height > image.shape[0]:
        raise ValueError("Sky region is outside the image")
    patch = image[y:y + height, x:x + width].astype(np.float64)
    if not np.isfinite(patch).all():
        raise ValueError("Choose a sky region with finite, valid coverage")
    center = np.median(patch)
    pixel_noise = 1.4826 * np.median(np.abs(patch - center))
    results = []
    for radius in radii:
        if radius < 1:
            raise ValueError("Aperture radii must be positive integers")
        diameter = 2 * radius + 1
        rows, cols = height // diameter, width // diameter
        if rows * cols < 12:
            raise ValueError(f"Too few disjoint apertures at radius {radius}. Use a larger sky region")
        dy, dx = np.ogrid[-radius:radius + 1, -radius:radius + 1]
        mask = dx**2 + dy**2 <= radius**2
        tiles = patch[:rows * diameter, :cols * diameter]
        tiles = tiles.reshape(rows, diameter, cols, diameter).transpose(0, 2, 1, 3)
        sums = (tiles[:, :, mask] - center).sum(axis=-1)
        aperture_noise = 1.4826 * np.median(np.abs(sums - np.median(sums)))
        independent = pixel_noise * np.sqrt(mask.sum())
        results.append({
            "radius_px": radius, "apertures": rows * cols,
            "pixels_per_aperture": int(mask.sum()), "pixel_sigma_mad": float(pixel_noise),
            "aperture_sum_sigma_mad": float(aperture_noise),
            "ratio_to_independent_pixels": float(aperture_noise / independent) if independent else None,
        })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fits_path")
    parser.add_argument("--roi", nargs=4, type=int, required=True, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    parser.add_argument("--radii", nargs="+", type=int, default=[2, 4, 8])
    parser.add_argument("--channel", choices=["red", "green", "blue", "mean"], default="mean")
    parser.add_argument("--order", choices=["TOP-DOWN", "BOTTOM-UP"])
    args = parser.parse_args()
    image, header = fits.getdata(args.fits_path, header=True)
    order = args.order or str(header.get("ROWORDER", "")).strip().upper()
    if order not in ("TOP-DOWN", "BOTTOM-UP"):
        parser.error("Verify orientation and specify --order")
    if image.ndim == 3 and image.shape[0] == 3:
        if args.channel == "mean":
            image = image.mean(axis=0, dtype=np.float64)
        else:
            image = image[["red", "green", "blue"].index(args.channel)]
    elif image.ndim != 2 or args.channel != "mean":
        parser.error("Expected monochrome FITS or three RGB planes")
    if order == "BOTTOM-UP":
        image = image[::-1]
    result = measure(image, args.radii, *args.roi)
    print(json.dumps({"file": args.fits_path, "roi": args.roi, "channel": args.channel, "measurements": result}, indent=2))


if __name__ == "__main__":
    main()
