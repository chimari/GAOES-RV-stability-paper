# Six-ROI spatial comparison of pressure response

This exploratory analysis addresses the second mock referee's suggestion to inspect the measured dispersion-direction pressure response over the detector. It is a 2D analysis and is **not** a line-by-line replication of the 1D wavelength coefficient measurement.

## Observations and bootstrap

`all_roi_measurements_with_selection.csv` is the 120-s-only recomputed global-acceptance set (1,318 frames, six ROIs). For each observing-date directory, retain at least two frames with P_MEAN span >=0.3 hPa and a total span <=12 h. The 318 retained directories contain 882 frames. Within each retained date calculate the mean covariance between pressure and cumulative dy and the mean pressure variance. The common coefficient is sum of per-date mean covariances divided by sum of per-date pressure variances. Frames within a date enter via a mean; dates with greater pressure variance exert more influence. The reference offset in accumulated dy cancels when each date is centered, but sequential tracking and measurement biases may remain.

Paired date-level bootstrap resamples the same 318 date directories across all six ROIs, 5,000 times (seed 20261204). The displayed observed coefficient bars are 95% percentile intervals, conditional on the selected dates, method, and input calibration, and exclude common calibration/monitor/model systematics. Paired ROI differences take shared images and references into account; they do not eliminate those systematics. Annual and one-date-exclusion results are descriptive, without causal separation of pressure, time, season, or temperature.

## Approximate local theoretical proxy

`local_dispersion_proxy.py` uses the 2023-08-02 1D IRAF aperture trace and ecidentify feature list (`apApNight`, `ecpilot_ref.center`), with positive-fit-weight features and a quadratic wavelength-vs-extracted-pixel fit per aperture. For each feature it approximates its central-slice raw detector position from the aperture trace and overscan geometry and selects it if its estimated position falls in the ROI rectangle. The result is 6–11 features in 2–3 apertures per ROI. It evaluates the Filippenko/Buck refractivity prediction at 975 to 976 hPa, 20 °C, 50% relative humidity, then converts to raw dy with that feature's local dispersion. The comparison takes the median across features. The orange bars in the plot show the feature min–max range, **not** a statistical uncertainty interval.

The proxy is not matched to the actual, possibly changing set of centroid features in each 2D ROI: it uses a single date, approximate central-slice positions, and not all five slices. 2D centroid weights, blends, point mapping, selected features and the trace can change. Consequently, measured/proxy discrepancies and ratios are only exploratory and do not identify a mechanical effect or precisely calibrate pressure monitoring. In particular the 1D −89/−80.8 m/s/hPa result is a different statistic with different spectral weighting and sample; it must not be identified with any individual ROI ratio.

`check_roi_margins.py` excludes features successively near the rectangle edge, as a limited proxy sensitivity check. It does not address all geometry or spectral-line systematics. The zero-margin medians are ~0.07828, 0.07674, 0.06203, 0.06291, 0.06917 and 0.06913 pixel/hPa for ROI 0–5, while 10-pixel margin medians are ~0.07803, 0.07645, 0.06215, 0.06291, 0.06911 and 0.06914. These are not confidence bounds.

## Reproduce

Run `python3 analyze_spatial.py`, `python3 local_dispersion_proxy.py`, `python3 check_roi_margins.py`, and `python3 compare_spatial.py`. Requires numpy, pandas and matplotlib. Derived inputs and code are included; no raw FITS. `roi_pressure_measured_vs_local_proxy.pdf` is an auxiliary figure and is not inserted into the present manuscript.
