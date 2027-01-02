# Operations and archive conventions

## Workspace

Use the subject's README, AGENTS.md and work log to identify the relevant session, historical recipe and approved revision. Preserve observed names and paths in existing archives. New folders may use English names. Organize source exposures as `raw/light/<session>`, `raw/dark/<session>`, `raw/flat/<session>`, `raw/bias/<session>` and `raw/darkflat/<session>`. Date-based session IDs such as `2026-12-31_22-21-11` prevent collisions. Keep uncertain files quarantined under the project's intake convention. Count SER frames as well as file count.

Keep `raw.sha256` and `out.sha256` relative to the project. Verify before and after import or copying. A mismatch calls for investigation or a verified alternate copy. Store executed scripts, frame lists, masks and transformation matrices under `script/vN`. Keep session logs, previews, temporary sequences and trials under `temp/vN`. Route TEMP and TMP to that session for the child process. Check copied historical recipes for absolute paths, working directory, output flags and parent-directory traversal before execution. Use independent copies for writable data because hard links share original bytes.

Allocate the next revision above the highest existing ID across `out`, `script` and `temp`. Record source, checksums, parameters, versions and model identifiers, exposure accounting, selection, geometry, crop, calibration omissions, failures and comparison findings. For an external delivery copy keep the archive master and verify the copy hash. Clean only a finished session explicitly approved for cleanup. Verify output and relocate reproducibility records before cleanup. Check real paths and avoid following links or junctions. Preserve unique data, other sessions, and the temp directory itself.

## Tools and CLI

Locate Siril CLI and `rc-astro.exe` on the host. On Windows check the installed Siril bin directory if it is absent from PATH. Verify local versions and supported flags. Use Siril scripts with an appropriate `requires` version, float32 and explicit input/output directories. Check help for `calibrate`, `register`, `seqapplyreg`, `stack`, solving and color calibration. Check exit status, log and the output before advancing.

For stellar fields prepare the linear copy in Siril. Run standalone XTerminator executable commands directly in the shell. Discover models using `--json` and confirm the actual ML version in the log. Version examples below reflect tested local models. Select compatible versions and document unavailable ones.

~~~powershell
$rc = (Get-Command rc-astro.exe -CommandType Application).Source
& $rc --json
& $rc bxt linear.fits -o sharp.fits --ml-version 5
& $rc sxt sharp.fits -o nebula.fits --ml-version 11
& $rc nxt nebula.fits -o clean.fits --ml-version 3.1
~~~

Run one stage at a time. Use fresh destinations and check finite samples and clipping before the next stage. Save the difference between the sharpened image and starless image before NoiseX. If NoiseX removes structures, compare a lighter pass and a bypass. Document the selected branch. A screen blend is a display operation and does not preserve linear flux.

## Helpers and delivery

Use Python with Astropy, NumPy and OpenCV. On Windows the Siril virtual environment is one possible existing interpreter. Commands below use Python from PATH.

~~~text
python scripts/inventory.py <source-file-or-directory> --sha256
python scripts/pair.py new <subject-directory>
python scripts/compare.py <previous.fits> <candidate.fits> --roi sky=700,100,200,150
python scripts/pair.py check <subject-directory>/out/v1
python scripts/pair.py export <subject-directory>/out/v1 --approved
python scripts/pair.py verify <subject-directory>/out/v1
~~~

Run export after the final revision is approved. The pair helper accepts `_with_stars.fits` and `_starless.fits` or the two legacy suffixes together. Confirm orientation against the input. All FITS helpers require a valid ROWORDER or a verified `--order` when it is absent. For lunar or planetary files pass the FITS path plus `--single`. A single image with unknown row order requires an explicit verified orientation. The compare helper's ROI coordinates are zero-based from the top left. Compare and check accept finite signed linear values. Export and verify require display values in [0,1]. Export holds one encoded image at a time and may still need substantial RAM.

Verification checks decoded 16-bit pixel values, PNG chunk integrity and uncompressed DEFLATE blocks. A valid existing export can be verified without rewriting it. A conflicting file requires investigation. After verification append relative SHA-256 entries and link the revision in the archive index.

- [Siril commands](https://siril.readthedocs.io/en/stable/Commands.html)
- [RC-Astro standalone](https://www.rc-astro.com/stand-alone-rc-astro-tools/)

## Delivery checks

Apply the final display stretch to working copies before exporting. A linear FITS can be within [0,1] and still look nearly black in a PNG viewer. The user approves a specific rendered revision. The caller passes `--approved` as an explicit attestation of that decision. The flag does not authenticate approval. Pair validation compares pixels in display order and rejects identical pairs, including identical PNG16 quantization at export. A pair must differ in at least nine spatial pixels. This is a minimum sanity check against single-pixel edits. Always inspect the removed-star layer and nebulosity manually to establish the quality of separation.

Use `python scripts/manifest.py create path/to/raw.sha256 raw/light/frame.fit` to create a new manifest without overwriting one. Paths are relative to the manifest. Use `python scripts/manifest.py verify path/to/raw.sha256` for existing manifests.

Manifest verification confines resolved paths to the manifest directory by default. For a known shared calibration library, pass `--root` with the common archive directory. This also applies to prior manifests containing sibling paths.

## Stellar extraction and recomposition

1. **Prepare the split.** Keep sharp and StarX starless on the same grid, linear scale and offset. Extract the signed stellar layer before running NoiseX on the nebula.
2. **Check alignment.** Phase correlation runs first. With low confidence, the helper compares the phase-suggested offset against zero on identical overlap, even beyond the regular search window. It also searches up to 24 pixels per axis and retries uncertain results out to 48 pixels on sufficiently large grids. Trimmed residuals reduce the effect of removed stars. A detected shift stops extraction even with the inconclusive-alignment override. Inspect rotation, scale and local doubles separately.
3. **If extraction stops, act on the reason.** For a detected shift, realign the inputs and rerun. If automatic matching is inconclusive, supply at least three well-separated compact bright knots visible in both files. Use zero-based coordinates from the top left. Each centroid pair must agree within 0.85 pixel. If neither method can establish alignment, stop unless you have checked it independently. Only then use `--allow-inconclusive-alignment`.
4. **Inspect the split and recombine.** Check the residual for negative bowls, duplicate centers and leaked filaments. Compare the reconstruction with the original sharpened layer. Doubled centers call for checking alignment and repeating the separation if needed.

For automatic alignment checks:

~~~text
python scripts/stars.py extract sharp.fits nebula.fits stars.fits
python scripts/stars.py render clean.fits stars.fits out/v1/target --black 0.012 --softness 0.005
python scripts/pair.py check out/v1
~~~

If automatic matching is inconclusive, replace the example coordinates with measured knots that are visible in both files:

~~~text
python scripts/stars.py extract sharp.fits nebula.fits stars.fits --landmark 145,220 --landmark 410,305 --landmark 580,162 --landmark-radius 8
~~~

Use the measured linear sky for black and tune softness against the target. Render adds the signed layer before one shared display curve and writes float32 mono or RGB FITS. With the original pre-denoise nebula, signed addition reconstructs the sharpened image up to float rounding. With the treated nebula, only the nebular base changes. The helper strips spatial WCS from display derivatives. Retain the astrometric master. Inspect the result with and without stars. A mono pair stays mono wherever the toolchain supports separation. If an external tool only accepts three planes, verify its documented input support and use equal channels on a temporary copy only if supported. Check channel agreement before returning to mono.

Measure sky with `aperture_noise.py` and stellar profiles or independent groups with `measure_detail.py`. See [quality control](quality-control.md) for arguments and interpretation. If RC-Astro or a licensed model is unavailable, preserve the linear master and report the blocked stage. Continue with suitable diagnostic work or a user-authorized alternative from the tool guide.

## Tested Siril starting point

The [native mono recipe](../recipes/siril/mono-native.ssf) uses Siril 1.4 and eight or more suitable light frames as a practical starting point. Run from a fresh working directory containing only mono FITS lights. Put a compatible master dark in its parent as `master-dark.fit`. The output is `linear-master.fit` in the parent. This recipe assumes one filter, consistent settings and sufficient stars. It uses no flats, CFA debayer or Drizzle. Adapt deliberately for those cases. Use a fresh session to prevent overwrites. Inspect calibration, registration, stack count and acceptance before promoting the resulting master.

~~~text
siril-cli -d /path/to/session/lights -s /absolute/path/to/recipes/siril/mono-native.ssf
python recipes/siril/smoke.py /absolute/path/to/siril-cli
~~~

The smoke test creates disposable synthetic inputs. It checks stack count, dimensions, float32 storage and calibrated background after registration. For PixInsight see [the operator workflow](pixinsight.md).
