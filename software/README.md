# Pressure correction utility

`gaoes_pressure_correct.py` corrects the wavelength axis of an extracted, linear-WCS GAOES-RV spectrum using the pressure difference between the target and its actual reference ThAr. The reference must be traceable and the required pressure headers must exist; otherwise the program stops. The default theory method assumes relative humidity 50% and the specified room temperature. An empirical coefficient is also available and should be treated as specific to the dataset on which it was measured. Run `python3 gaoes_pressure_correct.py --help` for all options.

Example (replace paths with actual input and ThAr archive locations):

```sh
python3 gaoes_pressure_correct.py spectrum_ecfw_1d.fits \
  --confirm-topocentric-air --method theory --dry-run
```

Confirm that the input is a topocentric air-wavelength spectrum and that its reference metadata really identify the ThAr used in the wavelength solution. Do not apply twice; the program records its correction and refuses existing outputs. The pressure is an average of the exposure start and end readings, not a continuous integration of the environment. The WCS scaling uses a pivot-wavelength approximation; its maximum deviation from the wavelength-dependent calculation is reported. It does not correct barycentric motion or account for stellar, guiding or telluric effects.

The accompanying six unit tests passed on the analysis machine. On a real spectrum, both theoretical and empirical methods were exercised, the flux array was unchanged and FITS checksums validated. Those checks do not establish a general stellar radial-velocity accuracy. Run `python3 -m unittest -v test_pressure_correct.py` with numpy and astropy installed.
