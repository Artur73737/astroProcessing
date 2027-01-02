"""Read bounded FITS image sections in display coordinates."""

import argparse

import numpy as np


def orientation(header, fallback=None):
    order = str(header.get("ROWORDER") or fallback or "").strip().upper()
    if order not in ("TOP-DOWN", "BOTTOM-UP"):
        raise ValueError(
            "Missing or invalid ROWORDER. Verify orientation and specify --order if absent."
        )
    return order


def image_hdu(hdus):
    for hdu in hdus:
        if hdu.is_image and len(hdu.shape) >= 2:
            return hdu
    raise ValueError("FITS contains no image HDU")


def region(hdu, order, x, y, width, height):
    rows, cols = hdu.shape[-2:]
    if min(x, y) < 0 or min(width, height) < 1 or x + width > cols or y + height > rows:
        raise ValueError("ROI is outside the image")
    start = y if order == "TOP-DOWN" else rows - y - height
    pixels = np.asarray(
        hdu.section[..., start : start + height, x : x + width], dtype=np.float64
    )
    if order == "BOTTOM-UP":
        pixels = pixels[..., ::-1, :]
    if not np.isfinite(pixels).all():
        raise ValueError("ROI contains nonfinite pixels")
    return pixels


def cli(main):
    try:
        main()
    except (ValueError, OSError, RuntimeError) as error:
        parser = argparse.ArgumentParser()
        parser.error(str(error))
