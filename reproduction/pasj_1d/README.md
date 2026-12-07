# Reprocessed GAOES-RV calibrations for the PASJ manuscript

This directory is the primary source for the manuscript's reprocessed 1D ThAr sample. It contains 604 target–reference pairs from 331 observing-date directories, with 120 s integrations. The reduction used a normalized-flat cutoff of 0.10 and a shift tolerance of 2 pixels. The supplement includes the processing manifest for all 439 directories reduced, including directories that contain only a reference.

- [Supplementary data ZIP](GAOES_RV_PASJ_1D_Supplementary_Data.zip): the exact manuscript supplement. It includes derived ThAr measurements, ROI comparisons, pressure and timing data, station comparisons, the processing manifest, and analysis scripts.
- [ThAr pairs](GAOES_604_pairs.csv), [pressure fit summary](fit_summary.csv), and [two-station comparison](jma_two_station_pressure_summary.csv): copies of the most frequently used tables from the supplement.
- [Manuscript calibration figures](../../figures): the PDF figures used for the calibration and environmental analyses. Fig. 8 contains Gaussian models reconstructed from fitted line centers and widths, with a signed equivalent detector-pixel scale. Stellar spectra, stellar residual measurements and the telluric figure are outside this release.

Earlier figure-specific directories are retained for archival reproducibility. Their trial samples and plotters can differ from the current calibration sample. Cite this directory using the immutable GitHub commit of the manuscript release.

## Replot the updated 1D figures

With Python, NumPy, pandas, Matplotlib, and scikit-learn installed, run:

```sh
python reproduction/pasj_1d/replot.py /path/to/local-output
```

The script extracts the required derived data and regenerates Figs. 6–10, 12 and A2 beneath the named output directory. Fig. 10 uses the supplied line-resolved bracketing residuals. Fig. 8 is saved as `fig08_gaussian_fit_alternative.pdf` by the plotter and appears under the manuscript filename in `figures/`.

The supplement contains no raw exposure files. Primary extraction requires the raw ThAr and flat frames, the external calibration files, and IRAF/PyRAF. The manifest identifies the tasks and configuration used for the reprocessing.
