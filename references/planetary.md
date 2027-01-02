# Planetary, lunar and solar processing

## Inspect the capture

Inventory SER dimensions, frame count, ColorID, stored bit depth, byte order and timestamp trailer. Inspect sample frames at the beginning, midpoint and end. Use capture logs to determine exposure, gain and UTC. Verify Bayer parity after cropping and verify RGB/BGR order. For AVI or other containers inspect the codec, pixel format and range before conversion. Preserve the original precision and timestamps. Apply compatible darks and flats before alignment when relevant. Compare row or column correction only if a fixed pattern is visible in sensor coordinates.

## Align and stack

1. Stabilize the input on a persistent feature. Use Planet/COG for a complete isolated disk and Surface for lunar or solar terrain. If the centroid wanders around Saturn's rings or a clipped disk, test a surface anchor. Inspect distant frames and keep enough margin for rings and satellites. Use PIPP for troublesome drift or lossless conversion when needed, then recheck frame order, Bayer pattern and timing.
2. Generate several quality cuts at matched output scale. For a first comparison use roughly 10%, 25% and 50%, then review the actual counts and quality distribution. Include a larger fraction when seeing is stable. Inspect poor frames for blur, clouds, drift and duplicates. Compare local and global quality estimates where appropriate.
3. Place overlapping alignment points over genuine texture. Avoid black sky, saturated areas and smooth ring segments. Try larger patches if tracking fails, smaller patches if the signal supports local warping. In AutoStakkert builds offering 48 and 104 pixel presets, compare them on the same lunar data. Rebuild the grid after changing settings. Test Multi-Scale, RGB Align and Ultra-smooth MAP independently. Inspect duplicated craters and seams before sharpening.
4. Save an unsharpened stack and session settings. Compare native and Drizzle when supported by the capture and project rules. AutoStakkert's available drizzle ratios and resampling option depend on the build. Check the actual scale and coverage. Respect the project's Siril preparation requirements before RC-Astro.

## Subject-specific checks

| Subject | Inspect |
| --- | --- |
| Moon | Distributed craters, terminator shadows, bright rims and mare texture. Match overlap, exposure and orientation for mosaics. Preserve RGB capture and label saturation-enhanced mineral color. |
| Jupiter | Limb, belts, ovals, moons and shadows. For extended sequences compare brief intervals before derotating. Measure disk outline, orientation and midpoint UTC for each stack in WinJUPOS. Inspect moon and shadow motion separately. |
| Saturn | Globe, ring ansae and Cassini Division across independent stacks. Check for artificial gaps, double edges and separate effects of rotation on globe and rings. |
| Mars and Venus | Phase, limb, dispersion and dark edge ringing. Verify whether surface or cloud detail repeats between videos. Label UV, IR and IR luminance composites. |
| Sun | For existing captures distinguish white light, H-alpha and Ca K. Check Newton rings, flat residuals, evolution and seam alignment. Document any combination of disk and prominence exposures. |

Compare the unsharpened stack with restrained wavelets or PSF-based deconvolution at matched brightness. Check onion rings, crater shadows, halos, Bayer texture and chromatic offset. Treat sharpening and denoise independently. Use a short or independent subset to verify faint features. Preserve an unprocessed control for scientific measurements. Star removal is for stellar fields. Test BlurX and NoiseX on planetary data only when requested and applicable, against a classical control.

- [AutoStakkert guides](https://www.autostakkert.com/wp/guides/)
- [SER specification](https://free-astro.org/images/5/51/SER_Doc_V3b.pdf)
- [AstroSurface](https://astrosurface.com/pageuk.html)
- [WinJUPOS workflow](https://www.skyatnightmagazine.com/astrophotography/astrophoto-tips/use-winjupos-derotate-planetary-images)

## Pick a stack fraction

Compare roughly 10%, 25% and 50% at matched brightness and sampling. Prefer the larger set if stable crater or belt edges stay equally distinct and the sky or quiet-surface noise falls. Move toward 10% when poorer frames create reproducible blur or ringing after identical sharpening. If different features favor different fractions, report that trade-off and preserve the plain stacks.
