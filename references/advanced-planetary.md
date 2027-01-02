# Advanced planetary, lunar and solar processing

## Short reference stacks and derotation

1. Read capture timestamps, UTC offset and cadence. Generate several unsharpened short stacks from independent intervals. Compare recognizable features at matched brightness and reference frame. Look for directional changes over time rather than assuming soft detail is caused by seeing.
2. For a rotating planet, estimate displacement in pixels across the planned time window and compare it with the measured feature width. Derotate only when timestamps and orientation are reliable. In WinJUPOS measure each image against its own time and geometry first. Check ephemeris outline, position angle, diameter and limb. A short stack is the control for testing a longer integration.
3. Inspect near-limb features, rings, transits, moon shadows and cloud boundaries separately. If a derotation produces a double feature, adjust geometry or shorten the integration. Preserve transient features in a separate frame or explicitly identify an epoch in a composite. For solar sequences do not assume the atmosphere or surface is static.

[BAA Jupiter observing guide](https://britastro.org/section_information_/jupiter-section-overview/b-a-a-guide-to-observing-jupiter)

## Recovering contrast at the observed scale

- Build a neutral RGB alignment before sharpening. Compare limb positions by channel, distinguish atmospheric dispersion from chromatic focus or mistaken Bayer ordering, and avoid repeated channel interpolation. Keep a working view at acquisition scale even when a display enlargement is requested.
- Compare restrained wavelets, regularized Richardson–Lucy with a plausible PSF, and a mild unsharp mask as separate candidates. Use ImPPG as a reproducible additional candidate for lunar or solar crops. Verify reversibility from saved settings and keep a plain stack. Compare profiles across crater rims, planetary limbs and satellite shadows for overshoot and undershoot.
- Do not use the bright edge or an isolated dark ring as the sole evidence of resolution. Examine faint neighboring features and independent stacks. Display both at the same brightness. For exceptionally faint patches, increase integration if the target is stable and acquisition supports it. Avoid using sharpening to compensate for insufficient signal.
- For solar products distinguish chromosphere, prominence and photosphere. Check Newton rings and flat fields on original frames. For animation registration choose limb stabilization or phase correlation according to the visible features. Test first and last frame, sequence brightness drift, and time-dependent structure before using interpolation.

[ImPPG documentation](https://github.com/GreatAttractor/imppg/blob/master/README.md) · [Siril deconvolution](https://siril.readthedocs.io/en/stable/processing/deconvolution.html)

## Cartography and texture preservation

Mission cartography uses observing geometry and radiometrically calibrated inputs. Use documented projection and ephemeris for a mapping deliverable. Check longitude convention, pole orientation, epoch and limb overlap. For lunar mosaics compare craters in each overlap and let mismatched illumination constrain blending. Photometric normalization depends on the viewing and illumination geometry. Avoid revealing alleged topography by high-pass filtering alone. Leave any unobserved surface blank or explicitly labeled.

[USGS map projection](https://astrogeology.usgs.gov/docs/how-to-guides/image-processing/map-projecting-images/) · [USGS photometric correction](https://isis.astrogeology.usgs.gov/9.0.0/Application/presentation/Tabbed/photomet/photomet.html)

## Practical rotation trigger

As an initial trial threshold, compare short stacks with derotation when a tracked feature moves roughly half the measured PSF width over the planned interval, or about one pixel for a two-pixel PSF. Check the actual limb and feature displacement. If the geometry or time is uncertain, use the short stack and record why.
