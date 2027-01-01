# Processing decisions by target and defect

Start with the least processed available product. Work through the first failing stage before making local cosmetic repairs. Record which candidate fixes the defect, which details it changes, and what remains uncertain.

| Situation | First branch | Acceptance check |
| --- | --- | --- |
| M42-like core and faint wings | Integrate exposure groups independently, measure common unsaturated stellar flux, and blend short-exposure core with a smooth support mask | Core structure matches short exposure. Stars and nebula cross the transition without seams or double contours. With no short exposures, use a smooth shoulder and report unresolved detail. |
| Reflection nebula around very bright stars | Compare original RGB channels, stellar radial profiles and the starless residual. Estimate optical halo on isolated stars before local corrections | The diffuse blue signal extends consistently beyond individual PSFs and appears in separate groups. Neighboring stars survive. |
| Galaxy outskirts or integrated flux nebula | Compare robust plane, masked grid and no subtraction. Use independent patches and preserve angular apertures | The model itself contains no target-like shape. Faint structure repeats in separate groups and stays consistent under reasonable sky models. |
| Emission nebula with dual-band capture | Keep broadband stars and narrowband nebula layers traceable. Inspect response curves and separately matched PSFs | Line assignment and color mapping are documented. Green suppression preserves supported O III. Remove continuum only with an appropriate matched reference. |
| Star clusters | Match color, avoid clipping and use a gentle contrast curve. Test separation independently if a starless counterpart is requested | Stellar density, bright-star color and close companions are preserved in the full image. Explain the limited nebular signal in the starless version. |
| Walking noise or repeating Bayer pattern | Check detector alignment, dithering, rejection and demosaic order. Compare separate frame groups | The residual follows detector pattern or sequence drift and is reduced upstream. Avoid directional filtering across real filaments. |
| Oversharp cores or synthetic texture | Compare original and restored images at the same levels, toggle denoise and resolution enhancement independently | Feature shape recurs in independent inputs and bright-edge profiles show no overshoot. Preserve scientific and cosmetic products separately. |
| Mosaic panel boundary | Check WCS, effective coverage, per-panel background and stellar flux before blending | No flux or sky jump across overlap. Mask transition does not create double stars. |
| Mixed or missing calibration | Inspect masters or camera metadata and test a compatible subset | Quantify residual sensor pattern and document unsupported calibration. New matching calibration is preferable to an aggressive gradient model. |
| Bright dots or satellite trails | Use frame-aligned rejection and inspect masks. With only one image, test a conservative Laplacian detector as a diagnostic | Real stellar peaks are retained. Any inpainting or interpolation is logged. |

## Complementary tools

- **Photutils** supports source masks, background maps, aperture measurement and PSF fitting. Use matched isolated stars and inspect fit residuals before using PSF estimates for restoration. [PSF photometry](https://docs.astropy.org/projects/photutils/en/stable/api/photutils.psf.PSFPhotometry.html)
- **ccdproc** can flag one-exposure cosmic rays with a Laplacian method. Supply compatible noise and gain assumptions, retain detection masks and compare with repeated-exposure rejection when available. [L.A.Cosmic](https://docs.astropy.org/projects/ccdproc/en/stable/api/ccdproc.cosmicray_lacosmic.html)
- **Montage** is an additional WCS mosaic path for many overlapping panels. Inspect overlap constraints and compare the recovered background to the individual panels. [Montage algorithms](https://irsa.ipac.caltech.edu/Montage/docs/algorithms.html)
- **reproject** supports WCS transformations and footprints. Choose resampling with the pixel scale and measurement units in mind. Check photometry and missing coverage per method. [Reprojection algorithms](https://docs.astropy.org/projects/reproject/en/latest/explanation/algorithms.html)

## A final review for publication

Review the complete field on a neutral display and inspect separate 100% crops of a bright core, a distinct faint structure, a clean sky patch, stars and at least one edge. Check black point, soft highlight compression, gradients and channel clipping. Repeat with the processed image and previous revision at matched scale. Record the choice and the trade-off in the work log. If an effect disappears in the master, separate data subsets or a different plausible reduction, withhold it from the publishable version.
