# GAOES-RV wavelength stability: calibration reproducibility

This repository provides ThAr calibration measurements, weather-pressure data and analysis code associated with the GAOES-RV wavelength-stability study. The study period is 2023-08-01 to 2026-07-31; the final 2D tracking excludes three problematic frames, and the main comparison sample uses 120-second ThAr exposures.

## Manuscript data and figures

The [reprocessed 604-pair sample and supplementary data](reproduction/pasj_1d/) are the reference for the PASJ manuscript. This directory includes the revised 1D extraction diagnostics, both JMA station comparisons, and scripts for redrawing the updated 1D figures. The manuscript calibration figures are in [`figures/`](figures/). Earlier trial data remain in the figure-specific reproduction directories.

## Contents

- `source/` — archived 2D and 1D measurement pipelines and IRAF helper scripts. See its README for provenance, verification hashes and limitations.
- `software/` — Python pressure-correction utility and tests for extracted spectra, with method and wavelength-system restrictions.
- `reproduction/` — figure-specific scripts and derived ThAr/pressure tables; each directory contains its own instructions. `2d_tracking.zip` contains the tracking logs and results. The archives `pressure_variability.zip` and `pressure_and_thar_plots.zip` contain their respective scripts and inputs.
- `figures/` — the calibration and pressure figures from the manuscript. The stellar telluric figure is intentionally omitted.
- `reproduction/GAOES_roi_proxy_sensitivity/` — 439-date sensitivity of the six-ROI pressure proxy, including archived ThAr/flat calibration inputs and diagnostic figure.
- `reproduction/GAOES_consecutive_thar/` — retrospective consecutive accepted-ThAr triplet comparison using the existing bracket-validation inputs.

## Scope and privacy

No stellar spectra, stellar line measurements, target names or celestial-exposure identifiers are intentionally included. The weather time series includes pressure and timestamps from all frame types, because this sampling was used to estimate pressure variability. Non-comparison identifiers in `reproduction/pressure_rate/pressure_frames.csv.gz` have been replaced with anonymous labels; its headers contain only timing and pressure information. ThAr identifiers are retained to reproduce pairing and exclusions.

## Reproducibility and limitations

The plotting sets reproduce results from saved derived measurements; they do not by themselves reproduce the primary extraction from raw FITS. Raw calibration frames are accessible through the SMOKA archive. Primary extraction also requires the appropriate IRAF/PyRAF installation, reference calibration files, task parameters and daily input files; these are not all bundled here. Some archival plotting sets and source-side README files retain earlier sample counts. The current 120-second sample and plotter entry point are listed above. The 2D execution-time source hash was not recorded and cannot be independently verified. See `source/README_JA.md` for details.

The pressure correction is a wavelength-axis correction for a topocentric, air-wavelength spectrum; it is not a barycentric correction, a telluric correction or a validation of stellar radial-velocity accuracy. The theoretical method assumes a nominal room temperature and relative humidity; these are not continuous measurements of conditions in the spectrograph. Check the script's documentation and applicability before use.

No software licence has yet been specified. Publication of this repository does not by itself grant a particular open-source licence.
