#!/usr/bin/env python3
"""Provisional RH 50%, local-dispersion prediction of 2D ROI 3 y drift."""
from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import dates as mdates
from matplotlib.patches import Patch
from theory import refractive_index_dry, refractive_index_humid

root=Path(__file__).resolve().parent
data=pd.read_csv(root/'all_roi_measurements_with_selection.csv')
data=data[(data.use_global)&(data.roi==3)&data.mjd.notna()].sort_values(['mjd','seq']).copy()
ref=data.iloc[0]
assert np.isfinite(ref.P_MEAN) and np.isfinite(ref.dy_abs)
# IRAF ecreidentify lines: aperture, echelle order, dispersion pixel,
# fitted wavelength, laboratory wavelength, width, kind, inclusion weight.
lines=[]
for row in (root/'ecpilot_ref.center').read_text().splitlines():
    a=row.split()
    if len(a)!=8: continue
    try:
        ap,order,pix,wave,lab=int(a[0]),int(a[1]),float(a[2]),float(a[3]),float(a[4]);weight=float(a[7])
    except ValueError: continue
    if ap in (12,13,14) and weight>0 and 0<pix<4200:
        lines.append((ap,order,pix,wave,lab))
cal=pd.DataFrame(lines,columns=['aperture','order','pixel','wave_air_A','lab_A'])
models={}
for ap,g in cal.groupby('aperture'):
    # Quadratic fit approximates the local gradient of the fitted ecidentify surface.
    models[ap]=np.poly1d(np.polyfit(g.pixel,g.wave_air_A,2))
roi=cal[(cal.pixel>=3100)&(cal.pixel<=3399)].copy()
roi['dispersion_A_per_pixel']=[np.polyder(models[int(ap)])(pix) for ap,pix in zip(roi.aperture,roi.pixel)]
# Air line wavelengths are converted approximately to vacuum wavelengths.
roi['wave_vac_A']=roi.wave_air_A*refractive_index_dry(roi.wave_air_A,1013.25,15.)
roi['n_ref']=refractive_index_humid(roi.wave_vac_A,float(ref.P_MEAN),20.,0.5)
nplus=refractive_index_humid(roi.wave_vac_A,float(ref.P_MEAN)+1,20.,0.5)
roi['theory_dy_pixel_per_hPa']=roi.wave_air_A*(roi.n_ref/nplus-1)/roi.dispersion_A_per_pixel
roi.to_csv(root/'roi3_reference_lines_and_dispersion.csv',index=False)
line_p=data.P_MEAN.to_numpy(float)[:,None]
nn=refractive_index_humid(roi.wave_vac_A.to_numpy()[None,:],line_p,20.,0.5)
shift=roi.wave_air_A.to_numpy()[None,:]*(roi.n_ref.to_numpy()[None,:]/nn-1)/roi.dispersion_A_per_pixel.to_numpy()[None,:]
data['theory_dy']=np.median(shift,axis=1)
data['measured_minus_theory']=data.dy_abs-data.theory_dy
data['day']=pd.to_datetime(data.date,format='%Y/%m/%d')
daily=data.groupby('day')[['P_MEAN','T_MEAN','dy_abs','theory_dy','measured_minus_theory']].median().sort_index()
calend=daily.T_MEAN.reindex(pd.date_range(daily.index.min(),daily.index.max(),freq='D'))
daily['outdoor_mean30']=calend.rolling(30,min_periods=7).mean().reindex(daily.index)
daily.to_csv(root/'daily_pressure_theory_and_residual.csv',index_label='date')
data[['date','frame','mjd','P_MEAN','dy_abs','theory_dy','measured_minus_theory']].to_csv(root/'frame_pressure_theory_and_residual.csv',index=False)
summary={'reference_frame':ref.frame,'reference_date':ref.date,'reference_P_hPa':ref.P_MEAN,'reference_y_pixel':ref.dy_abs,'n_calibration_lines':len(roi),'theory_20C_median_pixel_hPa':roi.theory_dy_pixel_per_hPa.median(),'theory_line_min_pixel_hPa':roi.theory_dy_pixel_per_hPa.min(),'theory_line_max_pixel_hPa':roi.theory_dy_pixel_per_hPa.max()}
pd.DataFrame([summary]).to_csv(root/'reference_summary.csv',index=False)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':10,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'ps.fonttype':42,'savefig.dpi':230})
fig,axes=plt.subplots(4,1,figsize=(10,9),sharex=True,layout='constrained',gridspec_kw={'height_ratios':[.8,1,1,1]})
for ax in axes:
    ax.axvspan(pd.Timestamp('2024-04-26'),pd.Timestamp('2024-08-07'),color='#cde3f3',alpha=.6,lw=0,zorder=0)
    ax.axvspan(pd.Timestamp('2024-08-07'),pd.Timestamp('2024-12-22'),color='#f9d9c2',alpha=.6,lw=0,zorder=0)
    ax.grid(alpha=.17,lw=.6);ax.set_axisbelow(True)
axes[0].scatter(daily.index,daily.P_MEAN,s=8,color='.35',alpha=.65,lw=0,rasterized=True)
axes[0].axhline(ref.P_MEAN,color='.35',lw=.8,ls=':');axes[0].set_ylabel('OUT-P [hPa]');axes[0].set_title('(a) Atmospheric pressure',loc='left',fontweight='bold',fontsize=10)
axes[0].legend(handles=[Patch(fc='#cde3f3',label='19 °C setting'),Patch(fc='#f9d9c2',label='21 °C setting')],loc='upper right',fontsize=8,ncol=2,framealpha=.9)
axes[1].scatter(daily.index,daily.dy_abs,s=9,color='#567fa4',alpha=.65,lw=0,rasterized=True,label='Measured')
axes[1].scatter(daily.index,daily.theory_dy,s=9,color='#ce6b38',alpha=.65,lw=0,rasterized=True,label='Pressure prediction')
axes[1].set_ylabel('$dy$ [pixel]');axes[1].set_title('(b) ROI 3: measured and pressure-predicted shifts',loc='left',fontweight='bold',fontsize=10);axes[1].legend(loc='upper right',ncol=2,fontsize=8,framealpha=.9)
axes[2].scatter(daily.index,daily.measured_minus_theory,s=9,color='#2f719b',alpha=.7,lw=0,rasterized=True)
axes[2].axhline(0,color='.55',lw=.6);axes[2].set_ylabel('$dy_{obs}-dy_{P}$ [pixel]');axes[2].set_title('(c) ROI 3: residual after pressure prediction',loc='left',fontweight='bold',fontsize=10)
axes[2].text(.01,.96,'RH 50% theory; fixed 20 °C; local dispersion from 2023-08-02',transform=axes[2].transAxes,va='top',fontsize=8,bbox=dict(fc='white',ec='none',alpha=.9))
axes[3].scatter(daily.index,daily.T_MEAN,s=7,color='#bbbbbb',alpha=.5,lw=0,rasterized=True,label='Observed-date median')
axes[3].scatter(daily.index,daily.outdoor_mean30,s=8,color='#c56137',alpha=.75,lw=0,rasterized=True,label='Previous 30 days')
axes[3].set_ylabel('OUT-T [°C]');axes[3].set_title('(d) Outdoor temperature',loc='left',fontweight='bold',fontsize=10);axes[3].legend(loc='upper right',ncol=2,fontsize=8,framealpha=.9)
axes[3].set_xlabel('Observation-date directory');axes[3].xaxis.set_major_locator(mdates.MonthLocator(interval=4));axes[3].xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
for ax in axes:ax.set_xlim(pd.Timestamp('2023-07-15'),pd.Timestamp('2026-08-15'))
for ext in ['png','pdf']:fig.savefig(root/f'roi3_theoretical_pressure_reconstruction.{ext}',bbox_inches='tight')
print(pd.DataFrame([summary]).to_string(index=False));print(roi[['aperture','pixel','wave_air_A','dispersion_A_per_pixel','theory_dy_pixel_per_hPa']].to_string(index=False))
