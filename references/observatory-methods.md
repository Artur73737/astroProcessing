# Observatory methods for independent acquisitions

Use the methods and quality checks below with the calibration data and sampling of the actual camera. Mission-specific pipelines depend on detector reference files and instrument metadata. For an existing amateur stack, recover the original exposures before attempting exposure-level calibration or rejection.

## Exposure-level products

- Preserve calibrated science pixels, a validity mask, integration or weight maps, and rejection diagnostics when available. Distinguish saturation, hot pixels, cosmic rays, trails, bad columns and missing coverage. Propagate masks through subsequent resampling. A zero-filled gap and a measured zero require different treatment.
- Record units at every stage. For example, electrons per exposure, electrons per second and surface brightness require different scaling. After multiplying a measurement by a factor, its variance scales by the square of that factor. Apply inverse-variance weights only when estimates share units and the normalization is accounted for. A frame's effective weight can vary across the field.
- Match the sky and field-star flux before outlier rejection. Inspect rejection maps around bright stellar profiles as well as over trails. Poor registration, PSF changes and clipped cores can cause legitimate signal to be rejected. Use time-ordered or motion-aligned processing for comets and moving features.
- Examine sensor-fixed structure in detector coordinates before resampling. Dithers help separate it from fixed sky structure. A camera with no compatible flats or no original exposures has a finite calibration ceiling.

[STScI stage 3 imaging](https://jwst-docs.stsci.edu/jwst-science-calibration-pipeline/stages-of-jwst-data-processing/calwebb_image3) · [Astropy CCD reduction](https://www.astropy.org/ccd-reduction-and-photometry-guide/v/dev/notebooks/05-03-Calibrating-the-flats.html)

## Registration, stacking and coverage

1. Fit global alignment first, then inspect astrometric residuals as vectors across the field. Consider a distortion model if there is a repeatable spatial pattern. Inspect matches on held-out stars. For mosaics select one output WCS, and make each calibrated source undergo as few resampling steps as possible.
2. Maintain separate quality branches when justified. Use an inclusive integration for faint diffuse emission and a sharper subset for resolution comparisons. Measure comparable sky noise, point spread functions and aperture fluxes before blending them. If a blend is warranted, use localized masks and preserve both contributing stacks. Overlapping input frames make these branches statistically dependent.
3. For mosaics refine scale and additive background using overlap between panels, ideally in a connected overlap graph. Choose a defensible sky reference. An extended target in every overlap can leave the additive zero point uncertain. Inspect native coverage, seam profiles and the star flux across the overlap before feathering. Use the footprint returned by reprojection and check the package's input-unit convention.
4. For Drizzle compare candidate plate scales and drop sizes using fractional-shift distribution, point spread functions, noise at matched angular apertures and coverage. Smaller drops can trade coverage for image sharpness. Weight and context products can reveal areas dominated by very few inputs. A native-pixel-scale Drizzle reference is useful when supported. Measure correlated noise using empty apertures close in size to the feature of interest. A single-pixel RMS alone understates uncertainty when nearby pixels are correlated.
5. For a PSF-aware integration compare conventional normalized weights first. Faint point-source detection, morphology and diffuse emission can favor different weighting. Advanced proper coaddition assumes background-dominated noise and meaningful PSFs and variance estimates. Verify on independent exposures or injected test sources before using it for a scientific measurement.

[HST DrizzlePac](https://www.stsci.edu/scientific-community/software/drizzlepac) · [Astropy reprojection](https://docs.astropy.org/projects/reproject/en/stable/api/reproject.reproject_exact.html) · [Proper coaddition](https://arxiv.org/abs/1512.06879)

## Stable backgrounds and resolution

- Consider a robust plane, masked grid or low-order smooth model. Fit on candidate empty sky with separate source and coverage masks. Increase sample size and mask dilation until faint halos no longer bias the fit. Compare the residual stack with a simple background model and a control. Where the target fills the field, constrain the model with external sky data or keep the zero-point uncertainty visible.
- Measure PSF from several stable, unsaturated isolated stars. Check width, eccentricity, wings and spatial variation. Match the sharper channel to a broader PSF on measurement copies before computing color ratios when PSF differences are visible. Keep full-resolution channel masters for subsequent experiments.
- Start deconvolution from a linear copy. Compare weak regularization and an unsharpened control. Stop when ringing around bright stars, negative bowls, halos, clumps or satellite-shadow rims first become visible. Inspect the residual between the input and the processed candidate reconvolved with the assumed PSF. Repeat under a range of plausible PSFs before accepting small features.
- For broad denoise or multiscale contrast, inspect the removed component at a common stretch. Masking a feature requires a transition wider than the filter's footprint. Verify structure recurrence with independently stacked groups. Retain the native low-contrast data as evidence.

[Photutils background guide](https://docs.astropy.org/projects/photutils/en/stable/api/photutils.background.Background2D.html) · [Siril deconvolution](https://siril.readthedocs.io/en/stable/processing/deconvolution.html)

## Public presentation and calibrated products

- Keep per-filter calibrated data and the final aesthetic composite separate. Record filter wavelength or line, assigned channel, relative scale, masks and stretch. For representative infrared color, use wavelength order as a starting point and label all assignments. Broadband relative color depends on instrument response, calibration and reference selection.
- Check empty sky for unwanted color, bright stars for clipped channels, and gradients for altered signal. Maintain display consistency with an embedded color profile where the exporter supports it and validate it in an ICC-aware viewer. Keep an unaltered working master. Ensure the image orientation and framing are consistent with the dataset when publishing a comparison.
- For NASA, ESA or other archive products, read the instrument's reduction notes, units, extensions and provenance. Choose suitable calibrated images or mosaics, check WCS and masks, and respect product-specific credits. A space-telescope composite used as a comparison aid belongs in a labeled separate panel. Blending external pixels into a terrestrial acquisition requires an explicit composite request and accurate provenance.
- Publish comparisons at matched scale. State which improvements are measured, which are presentational and which require new capture. Explain limitations such as a seeing-broadened PSF or irrecoverable saturation without assigning absolute quality ratings.

[NASA Webb color workflow](https://science.nasa.gov/mission/webb/science-overview/science-explainers/how-are-webbs-full-color-images-made/) · [JWST product types](https://jwst-pipeline.readthedocs.io/en/stable/jwst/data_products/product_types.html)
