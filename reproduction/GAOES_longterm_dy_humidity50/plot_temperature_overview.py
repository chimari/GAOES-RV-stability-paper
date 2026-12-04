#!/usr/bin/env python3
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib.dates as md
from matplotlib.patches import Patch
p=Path(__file__).resolve().parent
d=pd.read_csv(p/'daily_temperature_windows.csv',parse_dates=['date']).set_index('date')
s=pd.read_csv(p/'common_date_samples.csv',parse_dates=['date'])
plt.rcParams.update({'font.size':9,'pdf.fonttype':42,'savefig.dpi':220})
fig,(a,b)=plt.subplots(2,1,figsize=(10,7.4),layout='constrained',gridspec_kw={'height_ratios':[1.1,1]})
a.axvspan(pd.Timestamp('2024-04-26'),pd.Timestamp('2024-08-07'),color='#d6e7f5',alpha=.65)
a.axvspan(pd.Timestamp('2024-08-07'),pd.Timestamp('2024-12-22'),color='#f9dfca',alpha=.65)
a.scatter(d.index,d.measured_minus_theory,s=9,alpha=.7,color='#356994',label='Pressure-corrected $dy$',rasterized=True)
a.set_ylabel('$dy-dy_{P}$ [pixel]',color='#356994');a.tick_params(axis='y',colors='#356994');a.grid(alpha=.17)
t=a.twinx();t.plot(d.index,d.T_30_30,color='#bd612d',linewidth=1.3,label='Outdoor $T$, 30 d mean, delayed 30 d');t.set_ylabel('Lagged outdoor $T$ [°C; inverted]',color='#bd612d');t.tick_params(axis='y',colors='#bd612d');t.invert_yaxis()
a.text(.012,.035,'Pressure correction: fixed 20 °C, RH 50%',transform=a.transAxes,fontsize=7.6,bbox=dict(fc='white',ec='none',alpha=.88,pad=1.5))
a.set_title('(a) Pressure-corrected drift and lagged outdoor temperature',loc='left',fontweight='bold',fontsize=10)
a.xaxis.set_major_locator(md.MonthLocator(interval=4));a.xaxis.set_major_formatter(md.DateFormatter('%Y-%m'));a.set_xlabel('Observation-date directory')
a.legend(handles=[Patch(facecolor='#d6e7f5',label='19 °C setting'),Patch(facecolor='#f9dfca',label='21 °C setting')],loc='upper left',fontsize=8,ncol=2,framealpha=.95)
for period,color,label in [('20C 2025','#006a9f','2025'),('20C 2026','#d36a24','2026 (partial year)')]:
 z=s[s.period==period];x=z.T_30_30_C.to_numpy();y=z.residual_y_pix.to_numpy();r=np.corrcoef(x,y)[0,1];coef=np.polyfit(x,y,1);b.scatter(x,y,s=15,alpha=.6,color=color,label=f'{label}: r = {r:.3f}, N = {len(z)}',rasterized=True);xx=np.linspace(x.min(),x.max(),80);b.plot(xx,np.polyval(coef,xx),color=color,lw=1.3)
b.set(xlabel='30 d mean outdoor $T$, window ends 30 d earlier [°C]',ylabel='$dy-dy_{P}$ [pixel]');b.set_title('(b) Same 20 °C setting: separate yearly relations',loc='left',fontweight='bold',fontsize=10);b.grid(alpha=.17);b.legend(loc='best',fontsize=8,framealpha=.95)
for fmt in ['pdf','png']:fig.savefig(p/f'roi3_pressure_corrected_lagged_temperature_humidity50.{fmt}')
