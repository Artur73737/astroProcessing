"""Run the native mono recipe on deterministic shifted stars and a matching dark."""

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from astropy.io import fits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("siril", type=Path)
    args = parser.parse_args()
    recipe = Path(__file__).with_name("mono-native.ssf").resolve()
    with tempfile.TemporaryDirectory(prefix="astro-siril-") as work:
        root = Path(work)
        lights = root / "lights"
        lights.mkdir()
        rng = np.random.default_rng(42)
        y, x = np.indices((384, 384))
        stars = rng.uniform(30, 354, size=(100, 2))
        dark = np.full(y.shape, 0.008, dtype="float32")
        fits.writeto(root / "master-dark.fit", dark)
        for i in range(8):
            image = dark + 0.012 + rng.normal(0, 0.0003, y.shape)
            dx, dy = rng.uniform(-5, 5, size=2)
            for sx, sy in stars:
                image += 0.15 * np.exp(-((x - sx - dx) ** 2 + (y - sy - dy) ** 2) / 5)
            fits.writeto(lights / f"capture{i:02}.fit", image.astype("float32"))
        run = subprocess.run(
            [str(args.siril.resolve()), "-d", str(lights), "-s", str(recipe)],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        if run.returncode or not (root / "linear-master.fit").exists():
            raise SystemExit(run.stdout + run.stderr)
        image, header = fits.getdata(
            root / "linear-master.fit", header=True, memmap=False
        )
        assert image.shape == (384, 384)
        assert header["BITPIX"] == -32 and header["STACKCNT"] == 8
        assert (
            np.isfinite(image).all()
            and abs(np.median(image[20:-20, 20:-20]) - 0.012) < 0.001
        )
        print(
            "Siril smoke test passed: 8 dark-calibrated, registered mono frames, 384 x 384 float32."
        )


if __name__ == "__main__":
    main()
