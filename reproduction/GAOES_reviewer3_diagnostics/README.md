# Exploratory variance and ROI regressions

`exploration.py` reproduces two descriptive tests requested in the third mock review. The squared residual fit is an unweighted least-squares model with equal total weight per date and predictors |delta P|, elapsed time, and the absolute difference of target and reference local 60-minute pressure rates. This is not an independent physical variance decomposition: rates have uneven sampling, 75 of 232 pairs come from one date, the predictors covary, and the linear model does not enforce positive variance. The 1200-draw date bootstrap holds model selection fixed. The separately printed sensitivity removes 2026-02-06.

The 6-point ROI regression treats the six theoretical proxies as exact and fits measured = a*proxy + m. Its date bootstrap resamples the 318 measured-date covariances/variances in common; fixed-proxy intervals exclude large theoretical proxy uncertainties and unmatched lines/slices. Do not interpret its coefficients as a demonstrated decomposition of physical effects.

Run `OPENBLAS_NUM_THREADS=1 python3 exploration.py`. Inputs are derived tables, not raw FITS. See GAOES_pressure_rate_residual_midpoint and GAOES_roi_pressure_spatial for upstream provenance. Rate midpoints are computed from MJD-STR and MJD-END.
