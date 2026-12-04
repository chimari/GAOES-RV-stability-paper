> Corrected timing: exposure midpoints are computed from FITS MJD-STR and MJD-END. Earlier outputs used the MJD field as a midpoint; its convention varies and those outputs are superseded.

# Exploration of pressure-rate and pressure-difference dependence

The calculations use 604 120-s ThAr reference–target pairs from 331 observing-date directories, along with start/end pressure points reconstructed from all valid GRA frame headers. Pressure is recorded in 0.1 hPa steps; the weather-station update timing and pressure history between recordings are unknown.

## Local pressure-rate calculation

At each reference or target midpoint, gather pressure readings from the same date directory inside ±60 min (secondary sensitivity: ±30 min). Omit **both members of the ThAr pair**, merge identical timestamp readings by median, and fit pressure versus time by unweighted least squares. Require at least four unique timestamps, at least one on either side of the exposure midpoint, and a time span of at least 20 min (10 min for ±30 min). Both exposure rates must be available. The predictor is the target rate minus the reference rate. This avoids directly using the pair's own headers to estimate the local rate, but other data and weather readings may still be shared; it does not measure station latency or the continuous derivative.

Fit the theory-corrected velocity residual using an intercept, target-minus-reference pressure, and rate difference. Fits use either equal pair weight or equal total date weight. Intervals resample observing dates 3,000 times; they are conditional on the selection and chosen model. Date-grouped five-fold cross-validation estimates RMS on the same eligible subset for models with and without the rate term. It is not forward-in-time validation and the analysis choices are exploratory.

±60 min: 232 pairs / 113 dates. The date-weighted coefficient is −17.58 m/s per (hPa/h), 95% date-bootstrap interval [−35.68, −1.94]; corresponding date-weighted CV RMS is 42.36 → 41.84 m/s. One date (2026-02-06) accounts for 75 pairs. Removing that date gives coefficient −17.66, CV RMS 43.19 → 42.54 m/s. ±30 min: 104 pairs / 78 dates; coefficient −1.78, 95% [−14.98, +9.08]. On the 104-pair common sample, adding the rate term worsens CV RMS from 37.68 to 37.98 (60 min) or 38.10 m/s (30 min). Different windows and sampled dates yield different outcomes, so no pressure lag or operational improvement is established.

## Residual spread versus pressure difference

`pressure_bins_bootstrap.csv` compares the zero-centered pair-weighted RMS of the theory residual and the date-grouped-CV empirical-pressure residual in selected absolute-ΔP bins. The CV reuses the original per-date fold assignment and refits the empirical coefficient on the training folds after excluding the two non-120 s targets. The theory values in <0.5 and ≥4 hPa are 40.3 (193 pairs / 110 dates) and 66.5 m/s (32 pairs / 22 dates), respectively; empirical group-CV RMS is 40.4 and 59.3 m/s. The date bootstrap resamples whole date directories; uncertainty bars for CV use fixed predictions and do not include retraining or model-selection uncertainty. The bin choice is exploratory, rates and pressures may covary with time or season, and the bins have different observing/date distributions. These are not independent estimates of specific physical error components.

## Reproduction

Run `OPENBLAS_NUM_THREADS=1 python3 analyze.py`, `python3 sensitivity.py`, `python3 bin_uncertainty.py`, and `python3 plot_summary.py`. Inputs are derived pair data and the collected FITS-header table, not raw FITS images. Dependencies: numpy, pandas, scipy, scikit-learn, matplotlib. Output numeric CSVs and the two-panel PDF are included. `pressure_bins.csv` additionally contains an in-sample empirical fit; use `pressure_bins_bootstrap.csv` for the date-grouped-CV values shown in the summary plot and manuscript.


Public data note: weather pressures and timestamps from all frame types are included; non-comparison exposure identifiers are replaced by anonymous labels, and target names, coordinates, flux and other header fields are absent. Comparison frame IDs are retained for pair exclusion.
