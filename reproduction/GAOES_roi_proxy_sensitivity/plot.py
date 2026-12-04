from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
R=Path(__file__).resolve().parent
d=pd.read_csv(R/'daily_proxies.csv',dtype={'date':str});m=pd.read_csv(R/'measured.csv').sort_values('roi');f=pd.read_csv(R/'daily_proxy_regressions_fixed_measured.csv',dtype={'date':str});l=pd.read_csv(R/'leave_one_roi_out.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42})
fig,(a,b)=plt.subplots(1,2,figsize=(11,4.3),layout='constrained')
for i in range(6):
    v=d[d.roi==i].proxy.to_numpy();j=np.linspace(-.17,.17,len(v));a.scatter(np.full(len(v),i)+j,v,s=3,alpha=.3,color='#337da5',rasterized=True,label='Daily proxies' if i==0 else None)
a.scatter(range(6),m.theory_pixel_hPa,marker='_',s=140,color='#b64238',label='2023-08-02 proxy',zorder=4)
a.errorbar(range(6),m.coefficient_pixel_per_hPa,yerr=[m.coefficient_pixel_per_hPa-m.ci95_low,m.ci95_high-m.coefficient_pixel_per_hPa],fmt='o',ms=4,color='#1f2933',capsize=2,label='Measured: date bootstrap')
a.set(xlabel='ROI',ylabel='Pressure coefficient (pixel / hPa)',xticks=range(6));a.grid(axis='y',alpha=.2);a.legend(fontsize=8,frameon=False,loc='upper right');a.text(.02,.98,'(a)',transform=a.transAxes,va='top',weight='bold')
date=pd.to_datetime(f.date);b.scatter(date,f.slope,s=8,color='#337da5',alpha=.45,rasterized=True)
b.axhline(.5115976808436615,ls='--',lw=1.2,color='#b64238',label='2023-08-02 proxy')
b.set(xlabel='Calibration date',ylabel='Six-ROI slope (fixed measured coefficients)',ylim=(.46,.56));b.grid(alpha=.2);b.legend(frameon=False,fontsize=8);b.text(.02,.98,'(b)',transform=b.transAxes,va='top',weight='bold')
b.xaxis.set_major_locator(mdates.YearLocator());b.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
fig.suptitle('Sensitivity to daily wavelength solution; shared reference and extraction',fontsize=11)
for ext in ('png','pdf'):fig.savefig(R/f'roi_proxy_calibration_sensitivity.{ext}',dpi=180)
