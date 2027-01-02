"""Measure empirical aperture-sum noise in a source-free FITS region."""

import argparse
import json

import numpy as np
from astropy.io import fits
from fits_regions import cli, image_hdu, orientation, region


def measure(image, radii, x, y, width, height, source_mask=None, detrend=True):
    if min(x, y) < 0 or min(width, height) < 1:
        raise ValueError("Invalid sky region")
    if x + width > image.shape[1] or y + height > image.shape[0]:
        raise ValueError("Sky region is outside the image")
    patch = image[y : y + height, x : x + width].astype(np.float64)
    if not np.isfinite(patch).all():
        raise ValueError("Choose a sky region with finite, valid coverage")
    bad = (
        np.zeros(patch.shape, dtype=bool)
        if source_mask is None
        else source_mask[y : y + height, x : x + width].copy()
    )
    if detrend:
        yy, xx = np.indices(patch.shape, dtype=float)
        design = np.stack((np.ones_like(xx), xx / width, yy / height), axis=-1)
        keep = ~bad
        for _ in range(4):
            if keep.sum() < 12:
                raise ValueError("Too few usable pixels for background plane")
            coef = np.linalg.lstsq(design[keep], patch[keep], rcond=None)[0]
            residual = patch - design @ coef
            middle = np.median(residual[keep])
            sigma = 1.4826 * np.median(np.abs(residual[keep] - middle))
            if sigma <= 1e-12 * max(1, np.max(np.abs(patch))):
                break
            keep = ~bad & (np.abs(residual - middle) <= 4 * sigma)
        patch = residual
    if np.count_nonzero(~bad) < 12:
        raise ValueError("Too few unmasked sky pixels")
    center = np.median(patch[~bad])
    pixel_noise = 1.4826 * np.median(np.abs(patch[~bad] - center))
    results = []
    for radius in radii:
        if radius < 1:
            raise ValueError("Aperture radii must be positive integers")
        diameter = 2 * radius + 1
        rows, cols = height // diameter, width // diameter
        if rows * cols < 12:
            raise ValueError(
                f"Too few disjoint apertures at radius {radius}. Use a larger sky region"
            )
        dy, dx = np.ogrid[-radius : radius + 1, -radius : radius + 1]
        mask = dx**2 + dy**2 <= radius**2
        tiles = patch[: rows * diameter, : cols * diameter]
        tiles = tiles.reshape(rows, diameter, cols, diameter).transpose(0, 2, 1, 3)
        bad_tiles = bad[: rows * diameter, : cols * diameter]
        bad_tiles = bad_tiles.reshape(rows, diameter, cols, diameter).transpose(
            0, 2, 1, 3
        )
        valid = ~bad_tiles[:, :, mask].any(axis=-1)
        sums = (tiles[:, :, mask][valid] - center).sum(axis=-1)
        if sums.size < 12:
            raise ValueError(f"Too few unmasked apertures at radius {radius}")
        aperture_noise = 1.4826 * np.median(np.abs(sums - np.median(sums)))
        independent = pixel_noise * np.sqrt(mask.sum())
        results.append(
            {
                "radius_px": radius,
                "apertures": int(sums.size),
                "pixels_per_aperture": int(mask.sum()),
                "pixel_sigma_mad": float(pixel_noise),
                "aperture_sum_sigma_mad": float(aperture_noise),
                "ratio_to_independent_pixels": float(aperture_noise / independent)
                if independent
                else None,
            }
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fits_path")
    parser.add_argument(
        "--roi", nargs=4, type=int, required=True, metavar=("X", "Y", "WIDTH", "HEIGHT")
    )
    parser.add_argument("--radii", nargs="+", type=int, default=[2, 4, 8])
    parser.add_argument(
        "--channel", choices=["red", "green", "blue", "mean"], default="mean"
    )
    parser.add_argument("--order", choices=["TOP-DOWN", "BOTTOM-UP"])
    parser.add_argument(
        "--mask", help="Aligned monochrome FITS, nonzero marks excluded pixels"
    )
    parser.add_argument(
        "--keep-gradient",
        action="store_true",
        help="Measure the original levels without planar detrending",
    )
    args = parser.parse_args()
    with fits.open(args.fits_path, memmap=True) as hdus:
        hdu = image_hdu(hdus)
        image = region(hdu, orientation(hdu.header, args.order), *args.roi)
        shape = hdu.shape[-2:]
    mask = None
    if args.mask:
        with fits.open(args.mask, memmap=True) as hdus:
            hdu = image_hdu(hdus)
            if hdu.shape != shape:
                raise ValueError("Mask must be monochrome and match image dimensions")
            mask = region(hdu, orientation(hdu.header, args.order), *args.roi) != 0
    if image.ndim == 3 and image.shape[0] == 3:
        if args.channel == "mean":
            image = image.mean(axis=0, dtype=np.float64)
        else:
            image = image[["red", "green", "blue"].index(args.channel)]
    elif image.ndim != 2 or args.channel != "mean":
        parser.error("Expected monochrome FITS or three RGB planes")
    result = measure(
        image,
        args.radii,
        0,
        0,
        image.shape[1],
        image.shape[0],
        mask,
        not args.keep_gradient,
    )
    print(
        json.dumps(
            {
                "file": args.fits_path,
                "roi": args.roi,
                "channel": args.channel,
                "detrended": not args.keep_gradient,
                "measurements": result,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    cli(main)
