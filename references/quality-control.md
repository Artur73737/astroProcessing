# Quality control

## Build a fair comparison

Use the same field, orientation, angular scale, and comparable display levels. For Drizzle comparisons downsample a diagnostic copy to native scale and additionally inspect the two native grids. Compare at full field, 100% and with sky temporarily lifted. Pick two clean sky regions if available, one faint structure, a bright core, a bright star, faint neighbors and a corner. For planetary targets include quiet surface texture, the limb and empty sky. Record coordinates. Align duplicates before comparing.

Use `compare.py` on FITS at matched scale and in comparable units. MAD1 is the robust amplitude of the residual after Gaussian blur with sigma 1 pixel. It measures fine variation in a clean sky patch. The sigma 3–12 statistic requires at least 97 pixels on each side so the kernel has an interior measurement region. Its standard deviation includes both structure and noise, so it is a contrast proxy. Neither establishes angular resolution. Compare FWHM of isolated unsaturated stars and inspect profiles. Use equivalent stretch for numerical comparisons or explicitly report the effect of the changed rendering.

When original frames are available, integrate independent groups and look for the feature at the same position, scale and sign. First/last groups can expose drift or changing coverage. Odd/even groups can expose unstable fine structure. For two equal, independent integrations with equal noise, half their difference estimates the noise of their mean. Shared artifacts and temporal changes invalidate that estimate.

| Symptom | Inspect and test |
| --- | --- |
| Blotchy background | Compare before and after gradient removal, star separation, denoise and stretch. Separate chroma noise, fixed pattern and actual clouds. |
| Plastic or blurred nebula | Inspect the residual removed by denoise. Restore supported detail selectively from an earlier stage and compare against a no-denoise control. |
| New bright ridges or dark rings | Compare with the unsharpened control. Check PSF, deconvolution iterations and masks. Reject unsupported structures. |
| Green or purple stars | Check CFA, channel order, channel clipping and alignment first. Protect nearby faint stars and real emission during correction. |
| White core | Find the first clipped stage. Preserve unsaturated data. Mark unrecoverable areas when every exposure clips. |
| Empty starless patches | Inspect the removed layer and surrounding structure. Prefer a better separation. Declare local estimates or interpolation. |
| Edge seams or streaks | Examine exposure coverage and rejection maps, before and after crop. Compare the same area in separate integrations. |

For local edits verify a difference image outside the full mask and feather. Inspect each channel for nonfinite values, black and white clipping, and actual bit depth. Preserve negative samples in valid linear intermediates. Reopen FITS in linear display. For photometry and astrometry use calibrated linear products with validated geometry. Preserve a clear distinction between measurements and aesthetic renders.

- [Signal and noise](https://siril.org/tutorials/signal-to-noise/)
- [Siril deconvolution](https://siril.readthedocs.io/en/stable/processing/deconvolution.html)

## Noise across the scale of a feature

Run aperture measurements on valid, clean sky in matched linear units, after confirming the orientation. Repeat for independent sky regions. Choose radii covering the approximate angular scale of the feature, using different pixel radii where sampling differs.

~~~text
python scripts/aperture_noise.py stack.fits --roi 700 100 200 150 --radii 2 4 8
~~~

By default the helper removes a robust sky plane. Use `--mask` with an aligned monochrome FITS where nonzero excludes stars, halos and gaps. Compare with `--keep-gradient` to quantify planar structure. Compare robust aperture-sum variation with the independent-pixel estimate. The ratio can reflect correlated noise, gradients and unresolved structure. The helper does not identify clean sky automatically. Exclude stars, nebulosity, borders and mixed-coverage regions before using it. Apply the same aperture layout when comparing registered arrays. Use the measured aperture noise with separately measured signal if estimating a detection significance.

## Stellar widths and independent groups

~~~text
python scripts/measure_detail.py stars v3.fits v4.fits --star 883,265 --star 514,1740 --radius 10
python scripts/measure_detail.py groups even.fits odd.fits --roi 425 1450 450 350 --sigma 3
~~~

Use your own measured coordinates. Sample at least five isolated, unsaturated stars across the field. Measure on linear products for a resolution claim. The Gaussian-equivalent moment width is an approximation, sensitive to threshold, PSF wings and saturation. Inspect peak and offsets and compare medians at equal angular scale. As a starting diagnostic, investigate a consistent shift above 0.3 pixel or above 10% of the PSF width. Calibrate this threshold to sampling, registration and repeatability.

Group mode reports a translation estimate, phase response, high-pass correlation and half-difference MAD. Compare groups with matched flux scales and independent inputs. Low phase response or strong distortion requires inspection or local checks. A successful shift estimate alone does not establish feature authenticity. Report group metrics only for the region and filter measured.

For stellar widths, pass `--saturation` in the FITS pixel units if the detector or processing clipping limit is known. The helper also honors SATURATE and rejects obvious flat-topped cores. Resampling or smoothing can conceal saturation. Verify bright cores against original exposures. For independent groups, keep frame ID lists and verify they are disjoint. The helper rejects duplicate file identities and identical ROI pixels.

## Acceptance

Reject a render when an edge doubles, a clipped core grows, or a putative feature is missing in the independent inputs where it should be detectable. Accept a contrast change when it improves the intended structure at matched scale, preserves bright-star shapes and stays within the agreed sky-noise trade-off. Stop increasing strength once additional contrast is confined to noise or gives a worse result on the comparison crops.

For widths, a second local peak at least two pixels from the primary and above both 12% of the primary peak and six sky-noise units causes rejection. Profiles with an axis ratio of at least 1.4 produce a warning for possible blending or tracking blur. Close unresolved blends can still bias moment widths. Inspect the profiles of stars in crowded fields. The group helper estimates the relative flux slope on the aligned ROI when measurable and warns for deviations above 10%. The half-difference still uses the original groups and requires separate photometric normalization before interpretation.
