#!/usr/bin/env python3
from pathlib import Path
import argparse
import pandas as pd,matplotlib.pyplot as plt
from astropy.time import Time
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--aperture',type=int,default=8);a=p.parse_args();out=Path(a.output).expanduser().resolve()/'aggregate';d=pd.read_csv(out/'focus_lines_all.csv');d=d[(d.aperture==a.aperture)&(d.measurement_status=='measured')].copy()
if d.empty:raise SystemExit('No measured lines for this aperture')
d['datetime']=Time(d.mjd.to_numpy(float),format='mjd',scale='utc').to_datetime();fig,ax=plt.subplots(2,1,figsize=(11,7),sharex=True,layout='constrained')
for cat,g in d.groupby('intensity_group'):
 label=cat+'  '+', '.join(f'{v:.4f}' for v in sorted(g.lab_A.unique()))+' A';ax[0].scatter(g.datetime,g.fwhm_A,s=10,label=label);ax[1].scatter(g.datetime,g.peak_per_s,s=10,label=label)
ax[0].set_ylabel('Gaussian FWHM [A]');ax[1].set_ylabel('Peak per exposure sec');ax[1].set_xlabel('Date (UTC)');ax[0].legend(fontsize=8);ax[0].set_title(f'Aperture {a.aperture}: rebinned spectra, saturation not checked')
for x in ax:x.grid(alpha=.2)
fig.savefig(out/f'focus_aperture_{a.aperture:02d}.pdf');fig.savefig(out/f'focus_aperture_{a.aperture:02d}.png',dpi=150)
