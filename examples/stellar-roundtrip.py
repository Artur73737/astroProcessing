"""Generate a public synthetic stellar-field fixture and run the complete FITS workflow."""

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="A new directory for the generated fixture"
    )
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    out = root / "out" / "v1"
    out.mkdir(parents=True)
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    y, x = np.indices((192, 192))
    background = 0.012 + 0.02 * np.exp(-((x - 91) ** 2 + (y - 100) ** 2) / 2200)
    signal = np.zeros_like(background)
    for sx, sy in [(38, 42), (65, 130), (130, 62), (142, 126)]:
        signal += 0.12 * np.exp(-((x - sx) ** 2 + (y - sy) ** 2) / 8)
    hdr = fits.Header({"ROWORDER": "TOP-DOWN", "OBJECT": "Synthetic field"})
    neb = root / "nebula.fits"
    sharp = root / "sharp.fits"
    layer = root / "stars.fits"
    fits.writeto(neb, background.astype("float32"), hdr)
    fits.writeto(sharp, (background + signal).astype("float32"), hdr)

    def run(script, *arguments):
        subprocess.run(
            [sys.executable, scripts / f"{script}.py", *arguments], check=True
        )

    # Both generated arrays are known to share a pixel grid by construction.
    run("stars", "extract", sharp, neb, layer, "--allow-inconclusive-alignment")
    np.testing.assert_allclose(fits.getdata(layer), signal, atol=2e-8, rtol=0)
    run("stars", "render", neb, layer, out / "fixture", "--black", ".012")
    run("pair", "export", out, "--approved")
    run("pair", "verify", out)
    print("Known stellar layer recovered and both synthetic PNGs verified.")


if __name__ == "__main__":
    main()
