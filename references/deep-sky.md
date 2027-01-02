# Deep-sky processing

## Inventory and calibrate

Group exposures by camera, readout mode, binning, dimensions, gain, offset, temperature, exposure and filter. Verify Bayer pattern and offsets against a real frame. Use a matched master dark that includes the sensor offset. Subtract a compatible bias or dark-flat from flats before normalization and avoid subtracting the offset twice. Apply the normalized flat after subtracting the dark. Check amp glow before considering dark optimization, especially on CMOS. Validate flat linearity, illumination, optical orientation, filter and dust patterns. Compare calibrated pixels in consistent units and inspect cosmetic correction for lost stars.

Calibrate CFA frames before demosaicing. For native OSC integration, debayer once. For CFA Drizzle, follow the software's CFA workflow for undemosaiced calibrated frames. Keep monochrome filters and acquisition sessions separately traceable.

For Seestar exports inspect STACKCNT, LIVETIME, TOTALEXP, EXPTIME, FILTER and channel count together. Some RGB stacks retain a Bayer keyword. Compare orientation against a recognizable asymmetric feature. Refrain from applying a dark to an integrated RGB image. Record unknown internal calibration and missing source exposures. Treat LP and IRCUT as separate datasets until their geometry, PSF and photometric scaling are checked.

## Register and integrate

- Measure FWHM, weighted FWHM, roundness, star count, background and stellar flux. Review frame trends for focus drift, wind, clouds, rotation, satellites or dew. Choose a sharp reference with representative coverage. Save accepted IDs, rejected IDs and reasons.
- Check match residuals and star shapes at the center and corners. Account for distortion and field rotation. Preserve a coverage map when framing expands or data span many nights. If reusing transformations, verify original frame order, geometry and reference.
- Compare native and Drizzle when both are applicable. Inspect fractional shifts and sampling coverage, especially CFA channels. Square kernel with pixfrac 0.9 is a starting point for testing. Compare PSF and background at matched angular scale. Estimate storage before committing to a large run.
- Use normalization appropriate to changing transparency and background. Compare a median or robust mean for small samples. For larger sets, consider Winsorized sigma clipping with quality or noise weights. Inspect rejection maps for removed nebulosity, star cores or satellite trails. Record accepted exposure time and avoid combining overlapping integrations that reuse exposures.
- Preserve the full master. Crop a derivative using coverage and edge checks. Update WCS after geometric changes or verify a fresh solution.

## Model the background and color

Distinguish additive gradients from multiplicative illumination errors. Sample sky without extended target emission, reflection dust, halos or galaxy outskirts. Compare an untouched control, a robust RGB plane and a low-order polynomial or RBF if the residuals justify it. Reserve independent check patches and inspect the subtracted surface. For gradients changing over time, compare correction per exposure against a correction after integration. Check subtraction against independent exposure groups for faint structures.

For broadband data, validate plate solving and fit spectrophotometric calibration using appropriate sensor response, filters and catalog. Inspect matched stars and fit scatter. Use PCC or relative stellar balancing if curves are unavailable, and label that result accordingly. Suppression of green can remove real O III. Treat violet and green halos locally after checking clipping, chromatic registration and actual line emission.

Match geometry, PSF and flux before LRGB combination. Declare channel mappings such as HOO and SHO. Dual-band data cannot supply a missing sulfur channel. Estimate continuum before adding H-alpha to broadband RGB. For mosaics check overlapping stars, common projection, photometric scale and seams. For comets compare star-aligned and comet-aligned stacks and document the epochs of any composite.

## Develop the image

Run applicable RC-Astro tools using the standalone executables. Follow [operations](operations.md). Compare no denoise against moderate settings in identical display conditions. For model-induced clipping reduce the applicable strength or use a common RGB input scale with headroom. Compare with the pre-model input in bright cores and around weak stars.

Separate the stars on the linear image and measure the stellar component before denoising the nebula. Check both residual signs. Treat stars and nebulosity on a shared geometry. For recomposition use a validated linear sum or a declared display-space blend with highlight protection.

Use Asinh, GHS or curves according to the required tonal range. Track clipping in each channel. Raise faint nebulosity only where structure is supported by linearly processed data. Compare color and luminance separately and use masks to protect clean sky. For Orion or a bright galaxy core, integrate short and long exposures independently if available. Match PSF and flux on unsaturated overlap before masking the bright region into the longer integration. With a single exposure length, use highlight compression and disclose unresolved or saturated core detail.

References: [Siril calibration](https://siril.readthedocs.io/en/stable/preprocessing/calibration.html), [Drizzle](https://siril.readthedocs.io/en/stable/preprocessing/drizzle.html), [integration](https://siril.readthedocs.io/en/stable/preprocessing/stacking.html), [background extraction](https://siril.readthedocs.io/en/stable/processing/background.html), [SPCC](https://siril.readthedocs.io/en/stable/processing/color-calibration/spcc.html), [stretching](https://siril.readthedocs.io/en/stable/processing/stretching.html), [mosaics](https://siril.org/tutorials/mosaics/) and [comets](https://siril.org/tutorials/comet/).

## Initial frame selection

Flag frames with FWHM above 1.5 times the session median or stellar flux below 0.7 times the median as a starting review, using the same unsaturated stars. Check outliers by eye and compare a full and a strict stack where the choice materially affects depth. Reject a frame when tracking, clipping or contamination leaves measurable defects after integration. These starting thresholds need adjustment for sparse fields, varying PSF and different filters.
