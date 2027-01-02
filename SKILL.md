---
name: astro-processing
description: "Process and compare deep-sky, Seestar, planetary, lunar, and solar astrophotography from FITS, SER, videos, or existing stacks. Covers Siril CLI, calibration, Drizzle, PixInsight, RC-Astro, lucky imaging, color, HDR, and verified 16-bit delivery."
---

# Astro Processing

Respond in the user's language. Identify the exact target and acquisition session. Read the archive and subject instructions, README, and relevant work log before editing. A Seestar capture and a separately acquired image of the same catalog object are different datasets.

| Task | Read |
| --- | --- |
| Any processing run | [Operations and archive conventions](references/operations.md) |
| Deep sky, Seestar, mosaics, comets, HDR | [Deep-sky processing](references/deep-sky.md) |
| SER, planets, Moon, Sun | [Planetary processing](references/planetary.md) |
| Revisions, artifacts and comparisons | [Quality control](references/quality-control.md) |
| Observatory calibration, mosaics and faint detail | [Observatory methods](references/observatory-methods.md) |
| Planetary derotation, solar processing and cartography | [Advanced planetary processing](references/advanced-planetary.md) |
| Target-specific choices and artifact triage | [Processing decisions](references/processing-decisions.md) |
| PixInsight projects and operator procedure | [PixInsight workflow](references/pixinsight.md) |
| Tool selection or a missing capability | [Tool guide](references/tools.md) |

## Select the starting point

1. Inventory source headers, dimensions, sampling, orientation, integration time, acquisition settings, checksums and available disk space. Identify a light, an integrated linear stack, a stretched FITS and a preview by evidence from the data and provenance.
2. Start a new integration from the original sequence. Reuse an existing verified linear stack for a new rendering unless the user requests restacking. Request the sequence if there is only one light and no stack. For a local revision, start from the specified version and preserve pixels outside the correction, including the feathered transition.
3. Preserve originals, masters, previous revisions and manifests. Use independent working copies in the session directory. Follow the active project rules for Drizzle, naming, retention and export. A native-resolution request disables Drizzle and resampling throughout the production branch.
4. Save the original-scale or Drizzled linear integration under the project convention, typically `out/catalog_linear_raw_stack.fits`. Use a separate branch directory when that master already exists. Keep float32 through processing and retain the original signal before color, sharpening or stretch.

## When inputs or tools are unavailable

Request the missing sequence if only a single light is available. If a required RC-Astro executable or model is unavailable, preserve the linear master and finish independent checks. Ask before substituting a tool when the requested method matters. Flag calibration or alignment gaps that prevent a reliable result.

## Evaluate and deliver

Use a restrained control and compare candidates at matched orientation, scale and display levels. Check the center, faint structures, clean sky, stars and edges at 100%. Provide measurements with their region and limitations. Preserve real structures and disclose estimates, interpolations, blended exposures and model-dependent results.

For stellar fields deliver matched mono or RGB float32 FITS with and without stars. Use the project's filename convention. Allocate new revision IDs above all existing IDs. English names are the default for new portable projects, and the helper still recognizes historical suffixes. For isolated planets and lunar or solar disks, preserve the requested mono or RGB product and use the single-image workflow. Follow explicit project delivery requirements.

Keep previews in the session directory. Export approved versions only, as 16-bit PNG with compression level zero, and verify the decoded pixels against the FITS. Preserve the FITS, record the recipe and append checksums. Report what actually ran, which outputs were verified, and any material limitations.
