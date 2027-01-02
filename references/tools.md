# Tool guide

Choose tools by the processing problem. Inspect the installed version, dependencies and capabilities before invoking a tool. For optional comparisons, retain the same FITS geometry and a control from the established workflow.

| Tool | When to use it | Verify |
| --- | --- | --- |
| Siril CLI | Calibrate, register and integrate deep-sky captures, solve images, calibrate color and apply reproducible processing | Command availability and logs, registration residuals, coverage and rejection maps. [Command reference](https://siril.readthedocs.io/en/stable/Commands.html) |
| PixInsight | Existing projects, WBPP, LocalNormalization, DBE, SPCC, HDR composition and multiscale diagnostics | Process versions and parameters, normalization samples, masks and output precision. [Calibration reference](https://pixinsight.com/doc/docs/DC_tutorial/DC_tutorial.pdf) |
| RC-Astro standalone | Stellar aberration correction, star separation and denoise | EXE path, permitted models and actual ML version, bright-core clipping and before/after residuals. [Standalone tools](https://www.rc-astro.com/stand-alone-rc-astro-tools/) |
| ASTAP | Independent local plate solving and inspection of corner star sizes or tilt | Installed star database, field scale, plausible solution, residuals across the field. Treat a tilt indicator as a diagnostic alongside focus and aberration checks. [ASTAP](https://www.hnsky.org/astap.htm) |
| GraXpert | Independent gradient-removal trial on a linear copy | Compare its background model with a simple plane, hold out sky patches, and check real dust and emission. Record model and settings. [GraXpert](https://graxpert.com/) |
| StarNet++ | Alternative star separation when the established pass leaves artifacts and the user accepts an alternate tool | Installation and supported input, signed original-minus-starless residual, faint stars and bright halos. [Siril integration](https://siril.org/tutorials/integrated-starnet/) |
| AutoStakkert and PIPP | Local alignment and lucky imaging, with optional centering or conversion before stacking | Original frame order and precision, percentage and AP trials, timestamps, unsharpened output. [AutoStakkert guides](https://www.autostakkert.com/wp/guides/) |
| PlanetarySystemStacker | Independent lunar or planetary alignment branch when crater edges double or AP seams persist | RAM use, selected frames and matching unsharpened crops from both stackers. [PlanetarySystemStacker](https://github.com/Rolf-Hempel/PlanetarySystemStacker) |
| AstroSurface and WinJUPOS | Classical sharpening trials and planetary derotation | Ringing, repeatability, UTC, orientation, outline and satellite artifacts. [AstroSurface](https://astrosurface.com/pageuk.html), [WinJUPOS workflow](https://www.skyatnightmagazine.com/astrophotography/astrophoto-tips/use-winjupos-derotate-planetary-images) |
| ffprobe | Inspect video codec, stored pixel format, stream dimensions and timing | Compare container metadata with capture logs and sample frames. Use the SER header reader for SER-specific metadata. [ffprobe](https://ffmpeg.org/ffprobe.html) |
| Astropy, NumPy and OpenCV | Inspect headers, preserve WCS, calculate ROI statistics and verify exported PNGs | Data scaling, precision, array orientation and RGB/BGR order. [Astropy CCD reduction](https://docs.astropy.org/projects/ccdproc/en/stable/reduction_toolbox.html) |

For a GUI-only function, record the version and manual settings you actually used. Confirm executable and model availability before assigning a tool to a run. Keep source data local unless the user authorizes a remote service.

## When a tool is unavailable

Use Siril CLI for supported calibration, registration and integration when PixInsight is absent. If the CLI is unavailable, preserve the inputs and record an equivalent GUI recipe only if the installed program supports it. For missing plate-solving catalogs, continue with relative registration where viable and defer SPCC or use documented relative color. If StarX cannot run, use an authorized alternate separation tool or pause the starless branch and preserve the complete image. If noise reduction is unavailable, use restrained stretch with a measured noise baseline. Declare any change of tool or model in the work log.
