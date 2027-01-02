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
            self.assertIn(
                "Insufficient pair difference",
                self.invoke("pair", "check", *args, ok=False),
            )
            with_star[:, 15:18, 15:18] = 0.75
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

    def test_stellar_alignment_guard(self):
        from stars import check_registration

        rng = np.random.default_rng(42)
        image = rng.normal(size=(192, 192)).astype("float32")
        self.assertIn("Alignment proxy", check_registration(image, image))
        with self.assertRaisesRegex(ValueError, "misregistered"):
            check_registration(image, np.roll(image, 5, axis=1))

    def test_low_confidence_stellar_alignment_stops_before_writing(self):
        yy, xx = np.indices((128, 128))
        smooth = 0.01 + 0.02 * np.exp(-((xx - 62) ** 2 + (yy - 67) ** 2) / 850)
        stars = sum(
            0.16 * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 8)
            for x, y in [(30, 35), (60, 110), (103, 72)]
        )
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            header = fits.Header({"ROWORDER": "TOP-DOWN"})
            sharp = folder / "sharp.fits"
            neb = folder / "neb.fits"
            output = folder / "layer.fits"
            for background in (np.full_like(smooth, 0.01), smooth):
                fits.writeto(
                    sharp,
                    np.roll(background + stars, 6, axis=1).astype("float32"),
                    header,
                    overwrite=True,
                )
                fits.writeto(neb, background.astype("float32"), header, overwrite=True)
                self.invoke("stars", "extract", sharp, neb, output, ok=False)
                self.assertFalse(output.exists())

    def test_common_nebular_signal_and_landmarks(self):
        from stars import check_landmarks, check_registration

        y, x = np.indices((160, 160))
        diffuse = 0.012 + 0.02 * np.exp(-((x - 76) ** 2 + (y - 78) ** 2) / 850)
        stars = sum(
            0.2 * np.exp(-((x - u) ** 2 + (y - v) ** 2) / 6)
            for u, v in [(35, 42), (95, 65), (120, 125)]
        )
        self.assertIn("zero-pixel", check_registration(diffuse + stars, diffuse))
        for shift in (1, 3, 6):
            with self.assertRaisesRegex(
                ValueError, "displacement|misregistered|Inconclusive"
            ):
                check_registration(np.roll(diffuse + stars, shift, axis=1), diffuse)
        for shift in (12, -12, 19, 24):
            with self.assertRaisesRegex(ValueError, "displacement|misregistered"):
                check_registration(
                    np.roll(diffuse + stars, shift, axis=1),
                    diffuse,
                    allow_inconclusive=True,
                )
        points = [(37, 50), (100, 50), (75, 110)]
        features = sum(
            0.04 * np.exp(-((x - u) ** 2 + (y - v) ** 2) / 8) for u, v in points
        )
        self.assertIn(
            "3 common landmarks", check_landmarks(features + stars, features, points, 7)
        )
        with self.assertRaisesRegex(ValueError, "disagree"):
            check_landmarks(np.roll(features, 2, axis=1) + stars, features, points, 7)

    def test_stellar_override_checks_phase_candidates_and_wide_search(self):
        from unittest.mock import patch

        from stars import check_registration

        y, x = np.indices((192, 192))
        star_layer = sum(
            0.16 * np.exp(-((x - u) ** 2 + (y - v) ** 2) / 8)
            for u, v in [(35, 42), (95, 65), (120, 125), (70, 140), (140, 45)]
        )
        backgrounds = (
            0.012
            + 0.0004 * np.exp(-((x - 76) ** 2 + (y - 78) ** 2) / 1200)
            + 0.00003 * np.sin(x / 5) * np.cos(y / 7),
            0.012 + 0.02 * np.exp(-((x - 76) ** 2 + (y - 78) ** 2) / 850),
        )
        for field in backgrounds:
            self.assertNotIn("WARNING", check_registration(field + star_layer, field))
            for shift in (1, -1, 9, -9, 12, 20, 40, -40):
                moved = np.roll(field + star_layer, shift, axis=1)
                for override in (False, True):
                    with (
                        self.subTest(
                            shift=shift, override=override, contrast=field.std()
                        ),
                        self.assertRaisesRegex(
                            ValueError,
                            "Align before subtraction|misregistered|boundary",
                        ),
                    ):
                        check_registration(moved, field, allow_inconclusive=override)
            for dy, dx in ((9, 0), (40, 0), (-40, 0), (9, 9), (-40, 40), (40, 40)):
                with self.assertRaisesRegex(
                    ValueError, "Align before subtraction|misregistered|boundary"
                ):
                    check_registration(
                        np.roll(field + star_layer, (dy, dx), axis=(0, 1)),
                        field,
                        allow_inconclusive=True,
                    )
            with (
                patch("stars.cv2.phaseCorrelate", return_value=((-40.0, 0.0), 0.40)),
                self.assertRaisesRegex(ValueError, "phase candidate"),
            ):
                check_registration(
                    np.roll(field + star_layer, 40, axis=1),
                    field,
                    allow_inconclusive=True,
                )

    def test_one_pixel_phase_candidate_on_smooth_field(self):
        from unittest.mock import patch

        from stars import check_registration

        y, x = np.indices((192, 192))
        background = 0.012 + 0.0004 * np.exp(-((x - 76) ** 2 + (y - 78) ** 2) / 1200)
        stars = 0.16 * np.exp(-((x - 33) ** 2 + (y - 49) ** 2) / 8)
        sharp = background + stars
        with patch("stars.cv2.phaseCorrelate", return_value=((-1.0, 0.0), 0.40)):
            self.assertNotIn("WARNING", check_registration(sharp, background))
            for override in (False, True):
                with self.assertRaisesRegex(ValueError, "phase candidate"):
                    check_registration(
                        np.roll(sharp, 1, axis=1),
                        background,
                        allow_inconclusive=override,
                    )

    def test_blended_star_and_group_flux_warning(self):
        yy, xx = np.indices((25, 25))
        field = np.exp(-((xx - 12) ** 2 + (yy - 12) ** 2) / 8)
        companion = 0.65 * np.exp(-((xx - 17) ** 2 + (yy - 12) ** 2) / 8)
        self.assertIn("blends", star_metrics(field + companion)["profile_warning"])
        separated = 0.65 * np.exp(-((xx - 19) ** 2 + (yy - 12) ** 2) / 8)
        with self.assertRaisesRegex(ValueError, "Multiple significant peaks"):
            star_metrics(field + separated)
        a = np.random.default_rng(42).normal(size=(96, 96))
        result = group_metrics(a, a * 1.5 + 2, 3)
        self.assertAlmostEqual(result["flux_scale_b_over_a"], 1.5, delta=0.06)
        self.assertIn("more than 10%", result["flux_scale_warning"])

    def test_mono_stellar_workflow(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "out" / "v1"
            folder.mkdir(parents=True)
            data = np.full((32, 32), 0.012, dtype="f")
            sharp = data.copy()
            sharp[14:17, 14:17] += 0.04
            sharp[3, 3] -= 0.001
            header = fits.Header({"ROWORDER": "TOP-DOWN"})
            fits.writeto(folder / "sharp.fits", sharp, header)
            fits.writeto(folder / "neb.fits", data, header)
            layer = folder / "layer.fits"
            self.invoke(
                "stars",
                "extract",
                folder / "sharp.fits",
                folder / "neb.fits",
                layer,
                "--allow-inconclusive-alignment",
            )
            self.assertLess(fits.getdata(layer)[3, 3], 0)
            np.testing.assert_allclose(fits.getdata(layer) + data, sharp)
            self.invoke(
                "stars",
                "render",
                folder / "neb.fits",
                layer,
                folder / "target",
                "--black",
                ".012",
            )
            self.invoke("pair", "export", folder, "--approved")
            self.invoke("pair", "verify", folder)

    def test_pair_image_extension(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "out" / "v1"
            folder.mkdir(parents=True)
            data = np.full((3, 32, 32), 0.25, dtype="f")
            for suffix in ("starless", "with_stars"):
                if suffix == "with_stars":
                    data[:, 15:18, 15:18] = 0.75
                extension = fits.ImageHDU(
                    data, header=fits.Header({"ROWORDER": "TOP-DOWN"})
                )
                fits.HDUList([fits.PrimaryHDU(), extension]).writeto(
                    folder / f"target_{suffix}.fits"
                )
            self.invoke("pair", "check", folder)
            self.invoke("pair", "export", folder, "--approved")
            self.invoke("pair", "verify", folder)

    def test_invalid_roi_and_duplicate_groups(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "stack.fits"
            fits.writeto(
                path,
                np.zeros((64, 64), dtype="f"),
                fits.Header({"ROWORDER": "TOP-DOWN"}),
            )
            self.assertIn(
                "LABEL=X,Y,W,H", self.invoke("compare", path, "--roi", "bad", ok=False)
            )
            self.assertIn(
                "different stack files",
                self.invoke(
                    "measure_detail",
                    "groups",
                    path,
                    path,
                    "--roi",
                    "0",
                    "0",
                    "64",
                    "64",
                    ok=False,
                ),
            )

    def test_saturated_star(self):
        yy, xx = np.indices((21, 21))
        saturated = np.minimum(np.exp(-((xx - 10) ** 2 + (yy - 10) ** 2) / 8), 0.8)
        with self.assertRaisesRegex(ValueError, "flat-topped"):
            star_metrics(saturated)
        with self.assertRaisesRegex(ValueError, "Identical ROI"):
            group_metrics(saturated, saturated.copy(), 3)

    def test_manifest_boundary(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            outside = root / "outside.fit"
            outside.write_bytes(b"synthetic")
            project = root / "project"
            project.mkdir()
            manifest = project / "raw.sha256"
            self.assertIn(
                "leaves the allowed root",
                self.invoke("manifest", "create", manifest, "../outside.fit", ok=False),
            )
            self.assertFalse(manifest.exists())
            self.invoke(
                "manifest", "create", manifest, "../outside.fit", "--root", root
            )
            self.assertIn(
                "leaves the allowed root",
                self.invoke("manifest", "verify", manifest, ok=False),
            )
            self.invoke("manifest", "verify", manifest, "--root", root)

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
