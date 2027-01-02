# Rosette Nebula, Seestar native-resolution comparison

This example starts with an existing integrated LP master from 109 exposures of 20 seconds each. Both revisions use the same 1280 Ã— 2400 field. The local master SHA-256 is `340754c7907522b06a60ce4a37c0f34b89e72a7de2b7b496e134960695f9a7d4`. Paths below are relative to the C50 subject directory unless otherwise stated.

## Recipe

1. Preserve `out/native/catalog_linear_raw_stack.fits`. In the revision's working directory create a float32 RGB linear copy. The C50 recipe fits a robust RGB background plane and crops 80 pixels from each side of the original 1440 Ã— 2560.
2. Run BlurX ML5 (SN 0.37, SS 0.19), StarX ML11 and NoiseX ML3.1 (DN 0.59) on that copy. The C50 archive retains the exact recipe in `script/v4` and the run logs in `script/v4/diagnostics`.
3. With the registered exposures available, make two 55/54-frame interleaved diagnostic averages. Compare signs and strengths of broad features before applying contrast. In the archived run these groups came from the same registered sequence and shared calibration. Recreate that sequence from the selected input IDs if its temporary files were cleared.
4. Apply the linear-guided stretch and retain the established v3 background in low-signal areas with a gradual mask. Recompose the separately processed star layer. Keep the two RGB float32 FITS renderings in `out/v4`. The reuse of v3 sky makes this comparison a test of the rendering on the target, with a controlled sky baseline.
5. Check the FITS in Siril and compare identically positioned crops at 100%. The before/after crop for the arm uses x=425, y=1450, width=450 and height=350. Display both with the same transfer function.

## Before and after

![Rosette arm at native scale, v3 on the left and v4 on the right](rosette-v3-v4.jpg)

The left panel is v3 and the right panel is v4. Both are starless display crops at 100%. The JPEG is for illustration. The measurements below use the FITS files.

## Reproduce the measurements

Run these commands from the C50 directory with `<skill>` replaced by the checkout path.

```text
python <skill>/scripts/compare.py out/v3/C50_senza_stelle.fits out/v4/C50_senza_stelle.fits --roi sky=350,150,240,200 --roi arm=480,1540,220,220
python <skill>/scripts/aperture_noise.py out/v3/C50_senza_stelle.fits --roi 350 150 240 200
python <skill>/scripts/aperture_noise.py out/v4/C50_senza_stelle.fits --roi 350 150 240 200
python <skill>/scripts/pair.py check out/v4
```

| Measurement | Before, v3 | After, v4 |
| --- | ---: | ---: |
| Sky MAD1 | 0.000345169 | 0.000345169 |
| Arm 3â€“12 pixel contrast proxy | 0.0385882 | 0.0400713 |
| Arm MAD1, includes texture | 0.00406031 | 0.00423681 |

The arm contrast proxy rises about 3.8% with the revised boundary-safe metric. This measures a rendering change. Both data branches came from the same native integration. The full-resolution photographs and FITS inputs live in the author's archive.

## Verification notes

Siril verification ended with `Script execution finished successfully`. The v4 finished with finite pixels and zero samples equal to 0 or 1 in both deliverables. The run log is `script/v4/diagnostics/verify.log`. A separate local probe of the same installed `rc-astro.exe` on a 256 Ã— 256 C50 master crop accepted `--ml-version 3.1`, reported `NoiseXTerminator, ML version 3.1` and wrote its requested output. Check installed help and model inventory on other systems.

## Independent group and aperture records

The group averages used 55 and 54 exposures. The recorded minimum / 10th percentile / median valid-input counts for the comparison grid were 19 / 54 / 55 and 19 / 53 / 54. The historical run used these maps to gate contrast. In a separate replay, the 181 raw manifest entries verified, Siril regenerated all 109 registered LP frames, and the reconstructed integration matched the archived master pixel for pixel. The FITS file checksums differ because the replay writes a fresh header.

The replay rebuilt the two diagnostic maps by taking the green channel of each aligned exposure, flipping to display order, trimming 80 pixels per edge and sampling every fourth pixel. Each exposure was normalized to its sky median in map rows 40–84 and columns 90–169. The original diagnostic clipping limits were -0.12 and 0.8 in relative units. These are diagnostic maps at 320 × 600, separate from the native-resolution output. The groups use alternating sorted registered filenames.

| Map ROI, x y width height | Phase shift x/y, map px | High-pass correlation | Half-difference MAD |
| --- | ---: | ---: | ---: |
| Arm 104 357 120 103 | -0.046 / +0.018 | 0.814 | 0.02455 |
| Sky reference 85 40 85 60 | -0.075 / -0.005 | 0.821 | 0.02110 |
| Rim 15 233 95 87 | +0.046 / -0.041 | 0.835 | 0.02413 |

Measurements use the group helper with sigma 3 map pixels. Agreement in the sky reference shows why correlation alone is insufficient to identify nebulosity. Both groups share calibration and registration references. The half-difference summarizes disagreement in the normalized maps and is not the noise of the delivered display image.

The original aperture-sum MAD log, before planar detrending became the default, gave the same values for v3 and v4 in the two retained sky patches.

| Sky ROI origin | Radius 2 px | Radius 4 px | Radius 8 px |
| --- | ---: | ---: | ---: |
| 350,150 | 0.030452 | 0.096037 | 0.340547 |
| 820,250 | 0.028897 | 0.098387 | 0.339655 |

For those historical values, rerun with `--keep-gradient`. The default detrended values answer a separate question about variation after removal of a plane.

## Public reproducible companion

Run `python examples/stellar-roundtrip.py path/to/new-fixture-directory` from the checkout. It generates a mono FITS field with a known stellar layer, checks the extracted layer against that ground truth, builds both delivered FITS files, and verifies both PNG16 exports. The generated inputs are synthetic and do not reproduce the Rosette observation.
