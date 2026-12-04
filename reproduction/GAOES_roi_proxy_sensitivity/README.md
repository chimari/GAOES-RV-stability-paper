# Sensitivity of the six-ROI pressure proxy

This set tests how the dispersion-based ROI proxy changes when the daily aperture trace and ThAr wavelength solution are varied. It uses 439 processed observing-date directories and fixes the previously measured six ROI coefficients. The daily solutions inherit a common reference and are not independent. The 2.5th, 50th and 97.5th percentiles of the descriptive slopes are 0.5054, 0.5113 and 0.5165; they are not confidence limits on the physical response. Leaving one ROI out of the original 2023-08-02 fit gives slopes between 0.473 and 0.535. The inputs do not capture the actual line weights of all five slices, coordinate-mapping systematics, or every model uncertainty; a slope of 0.51 is not a measured refractivity fraction. See the paper for the methods and restrictions.

## Inputs and execution

`inputs/nights.tar.xz` contains the two archived IRAF database files `apApNight` and `ecpilot_ref.center` for each of 439 dates. These files represent ThAr and flat-derived calibrations; they do not include raw FITS or stellar spectra. The archive SHA-256 is `1e7dce5f4a40bbd76bfc34922d47ed61c87fc1fe4f05e04cdd26a8d7c6`.

From this directory, with Python 3, NumPy, pandas and Matplotlib:

```sh
tar -xJf inputs/nights.tar.xz -C inputs
OPENBLAS_NUM_THREADS=1 python3 analyze.py
python3 plot.py
```

`analyze.py` verifies the 2023-08-02 proxy against `measured.csv`. It writes per-line and per-date proxy tables, the fixed-measurement regressions, line/aperture resampling sensitivity, leave-one-ROI-out results, and a failure list. `daily_proxies.csv` and `daily_proxy_regressions_fixed_measured.csv` are included for convenient inspection. Resampling of 2–3 apertures or a small number of lines is a sensitivity exercise, not an uncertainty estimate for the full 2D measurement. Some dates have as few as two identified lines in one ROI. Requiring at least five lines and two apertures in every ROI leaves 422 dates and gives a descriptive slope percentile range of 0.5056–0.5164.

The plot uses the daily proxies, the original 2D coefficients and their existing conditional date-bootstrap intervals. It is a diagnostic figure, not a substitute for the main manuscript figures.
