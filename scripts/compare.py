"""Compare matched FITS regions in their original units, including signed data."""

import argparse

import cv2 as cv
import numpy as np
from astropy.io import fits
from fits_regions import cli, image_hdu, orientation, region


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+")
    parser.add_argument(
        "--roi", action="append", required=True, metavar="LABEL=X,Y,W,H"
    )
    parser.add_argument("--order", choices=["TOP-DOWN", "BOTTOM-UP"])
    args = parser.parse_args()
    shape = None
    for path in args.images:
        with fits.open(path, memmap=True) as hdus:
            hdu = image_hdu(hdus)
            if len(hdu.shape) != 2 and (
                len(hdu.shape) != 3 or hdu.shape[0] not in (1, 3)
            ):
                raise ValueError("Expected monochrome or RGB FITS")
            if shape is not None and shape != hdu.shape:
                raise ValueError("Comparison requires matched image dimensions")
            shape = hdu.shape
            order = orientation(hdu.header, args.order)
            print(path, shape, order)
            for box in args.roi:
                try:
                    label, coords = box.split("=", 1)
                    x, y, width, height = map(int, coords.split(","))
                    if not label.strip():
                        raise ValueError
                except ValueError:
                    parser.error(
                        f"Invalid ROI {box!r}. Expected LABEL=X,Y,W,H, e.g. sky=0,0,120,120"
                    )

                if min(width, height) < 24:
                    raise ValueError("ROI dimensions must be at least 24 pixels")
                pixels = region(hdu, order, x, y, width, height)
                light = pixels if pixels.ndim == 2 else pixels.mean(axis=0)
                residual = (light - cv.GaussianBlur(light, (7, 7), 1))[3:-3, 3:-3]
                mad = 1.4826 * np.median(np.abs(residual - np.median(residual)))
                coarse = "unavailable (requires 97x97)"
                if min(width, height) >= 97:
                    band = cv.GaussianBlur(light, (19, 19), 3) - cv.GaussianBlur(
                        light, (73, 73), 12
                    )
                    coarse = float(band[36:-36, 36:-36].std())
                print(
                    label,
                    "medians",
                    np.median(pixels, axis=(-2, -1)),
                    "MAD1",
                    mad,
                    "std3-12",
                    coarse,
                )


if __name__ == "__main__":
    cli(main)
