import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from aperture_noise import measure
from measure_detail import group_metrics, star_metrics


class Helpers(unittest.TestCase):
    def invoke(self, script, *args, ok=True):
        result = subprocess.run(
            [sys.executable, ROOT / "scripts" / (script + ".py"), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def test_signed_small_roi_and_orientation(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "image.fits"
            image = np.zeros((128, 128), dtype="f")
            image[10, 10] = -0.00001
            fits.writeto(path, image)
            args = (path, "--roi", "sky=0,0,24,24")
            self.assertIn("ROWORDER", self.invoke("compare", *args, ok=False))
            self.assertIn(
                "unavailable", self.invoke("compare", *args, "--order", "TOP-DOWN")
            )

    def test_versions_and_export(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "out/v2").mkdir(parents=True)
            self.invoke("pair", "new", root)
            revision = root / "out/v3"
            image = np.full((3, 32, 32), 0.25, dtype="f")
            for suffix in ("with_stars", "starless"):
                fits.writeto(revision / f"target_{suffix}.fits", image)
            self.assertIn("ROWORDER", self.invoke("pair", "check", revision, ok=False))
            args = (revision, "--order", "TOP-DOWN")
            self.invoke("pair", "export", *args, ok=False)
            self.assertIn("identical", self.invoke("pair", "check", *args, ok=False))
            self.assertIn(
                "identical",
                self.invoke("pair", "export", *args, "--approved", ok=False),
            )
            self.assertFalse(list(revision.glob("*.png")))
            with_star = image.copy()
            with_star[:, 16, 16] = 0.75
            fits.writeto(revision / "target_with_stars.fits", with_star, overwrite=True)
            self.invoke("pair", "export", *args, "--approved")
            self.invoke("pair", "verify", *args)
            image[0, 0, 0] = -0.001
            fits.writeto(revision / "target_starless.fits", image, overwrite=True)
            self.invoke("pair", "check", *args)
            self.assertIn(
                "[0,1]", self.invoke("pair", "export", *args, "--approved", ok=False)
            )

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            data = folder / "test frame.fits"
            data.write_bytes(b"synthetic data")
            manifest = folder / "raw.sha256"
            self.invoke("manifest", "create", manifest, data.name)
            self.invoke("manifest", "verify", manifest)
            data.write_bytes(b"changed")
            self.assertIn(
                "SHA-256 mismatch",
                self.invoke("manifest", "verify", manifest, ok=False),
            )
            self.invoke("manifest", "create", manifest, data.name, ok=False)

    def test_no_image_hdu(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "empty.fits"
            fits.PrimaryHDU().writeto(path)
            self.assertIn("no image HDU", self.invoke("inventory", path, ok=False))

    def test_aperture_gradient_and_mask(self):
        rng = np.random.default_rng(42)
        image = rng.normal(size=(512, 512))
        ramp = np.arange(512) / 8
        baseline = measure(image, [4], 0, 0, 512, 512)[0]
        self.assertGreater(
            measure(image + ramp, [4], 0, 0, 512, 512, detrend=False)[0][
                "ratio_to_independent_pixels"
            ],
            3,
        )
        injected = image + ramp
        injected[:40, :40] += 500
        mask = np.zeros(image.shape, dtype=bool)
        mask[:40, :40] = True
        measurement = measure(injected, [4], 0, 0, 512, 512, mask)[0]
        self.assertLess(
            abs(
                measurement["aperture_sum_sigma_mad"]
                / baseline["aperture_sum_sigma_mad"]
                - 1
            ),
            0.06,
        )
        self.assertLess(measurement["apertures"], baseline["apertures"])

    def test_star_width_and_group_shift(self):
        yy, xx = np.indices((81, 81))
        image = np.exp(-((xx - 40) ** 2 + (yy - 40) ** 2) / 8)
        self.assertAlmostEqual(
            star_metrics(image[30:51, 30:51])["major_fwhm_px"], 4.71, delta=0.4
        )
        texture = np.random.default_rng(42).normal(size=(81, 81))
        result = group_metrics(texture, np.roll(texture, 2, axis=1), 3)
        self.assertAlmostEqual(result["shift_x_px"], 2, delta=0.25)


if __name__ == "__main__":
    unittest.main()
