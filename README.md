<h1 align="center">Astro Processing</h1>
<p align="center">A Codex skill for deep-sky, planetary, lunar, and solar image processing</p>
<p align="center">
  <a href="#quick-start">Quick start</a><br>
  <a href="#workflows">Workflows</a><br>
  <a href="#tools-and-helpers">Tools and helpers</a><br>
  <a href="#delivery-and-verification">Delivery and verification</a>
</p>

## Quick start

Place the repository contents in an `astro-processing` skill directory that Codex can discover, with `SKILL.md` at its root. For a new local copy using the default Codex user directory:

```powershell
git clone https://github.com/Artur73737/astroProcessing.git "$HOME/.agents/skills/astro-processing"
```

Install the image-processing applications required for your workflow. The Python helpers use Astropy, NumPy and OpenCV. Use an existing suitable environment or install the dependencies in a virtual environment.

```text
python -m pip install -r requirements.txt
```

Open your astrophotography workspace in Codex and give the skill a target and source.

> Use $astro-processing on my Seestar M42 stack at native resolution. Compare the core, faint wings and sky with the previous version and prepare FITS with and without stars.

> Use $astro-processing on these lunar SER recordings. Compare two alignment-point sizes on the same frames and show the crater rims at 100%.

## Workflows

| Input | Workflow | Deliverable |
| --- | --- | --- |
| Deep-sky light frames and calibrations | Calibrate, register, select and integrate in Siril. Check native sampling or Drizzle, background, color and stretch. | Linear master and matched stellar and starless FITS |
| Seestar stack or existing linear FITS | Verify provenance and sampling, then develop the linear data and compare with the previous revision. | Revised FITS and comparison crops |
| Planetary, lunar or solar video | Inspect capture metadata, compare lucky-imaging stacks, then refine alignment, color and detail. | Unsharpened reference and processed FITS |
| Approved FITS revision | Export 16-bit PNG at compression level zero and verify decoded pixels. | Verified PNGs with original FITS preserved |

<details>
<summary>Open the field guides</summary>

- [Skill entry point](SKILL.md)
- [Deep-sky processing](references/deep-sky.md)
- [Planetary, lunar and solar processing](references/planetary.md)
- [Quality control](references/quality-control.md)
- [Operations and archive conventions](references/operations.md)
- [Observatory methods](references/observatory-methods.md)
- [Advanced planetary processing](references/advanced-planetary.md)
- [Processing decisions](references/processing-decisions.md)
- [PixInsight workflow](references/pixinsight.md)
- [Siril native mono recipe](recipes/siril/mono-native.ssf)
- [Tool selection guide](references/tools.md)

</details>

## Tools and helpers

Siril and standalone RC-Astro cover the main stellar-field workflow. The tool guide also covers PixInsight, ASTAP, GraXpert, StarNet++, AutoStakkert, PIPP, PlanetarySystemStacker, AstroSurface, WinJUPOS and ffprobe. These applications are installed separately. Check feature and model availability on your system.

| Helper | Use |
| --- | --- |
| [inventory.py](scripts/inventory.py) | Read FITS and SER metadata, check payload sizes and calculate optional SHA-256 digests |
| [compare.py](scripts/compare.py) | Measure fine variation, background RGB medians and local contrast in aligned FITS regions |
| [aperture_noise.py](scripts/aperture_noise.py) | Measure sky fluctuations across multiple aperture sizes |
| [measure_detail.py](scripts/measure_detail.py) | Measure stellar widths and check alignment and structure agreement across independent stacks |
| [manifest.py](scripts/manifest.py) | Create and check SHA-256 manifests |
| [stars.py](scripts/stars.py) | Extract a signed stellar layer and render matched mono or RGB pairs |
| [pair.py](scripts/pair.py) | Reserve revisions, verify matched FITS, and export or verify 16-bit RGB and grayscale PNGs |

```text
python scripts/inventory.py path/to/capture.ser --sha256
python scripts/pair.py check path/to/subject/out/v1
```

[Worked Rosette example and reproducible synthetic companion](examples/rosette-v3-v4.md)

Run the synthetic regression checks with `python -m unittest discover -s tests -v`. The workflow runs on Python 3.12 on Windows and Linux.

## Delivery and verification

> [!NOTE]
> The skill keeps linear masters and previous revisions available. Approve a specific revision before requesting PNG export.

Field comparisons use matched geometry and inspect real structures, star profiles and unclipped cores. The guide explains how to distinguish a contrast gain from evidence of new detail. Each project's work log records settings, measurements and processing limits.

<details>
<summary>Example subject layout</summary>

```text
subject/
  raw/
    light/
    dark/
    flat/
  script/v1/
  temp/v1/
  out/
    catalog_linear_raw_stack.fits
    v1/
      target_with_stars.fits
      target_starless.fits
  raw.sha256
  out.sha256
```

</details>

## License

The skill documentation and software are licensed under [GNU GPL version 3](LICENSE) (GPL-3.0-only). The Rosette example photograph is excluded from that license. Third-party applications and models retain their own licenses.
