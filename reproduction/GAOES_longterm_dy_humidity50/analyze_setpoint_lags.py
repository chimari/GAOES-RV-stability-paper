#!/usr/bin/env python3
"""Setpoint-stratified lag study of theory-pressure-corrected ROI 3 dy."""
from pathlib import Path
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as md

R=Path(__file__).resolve().parent
wins=[15,30,60];lags=[0,15,30,45,60]
periods=[('20C early','2023-08-01','2024-04-18'),('19C','2024-04-26','2024-08-06'),('21C','2024-08-07','2024-12-21'),('20C 2025-26','2025-01-10','2026-07-31'),('20C 2025','2025-01-10','2025-12-31'),('20C 2026','2026-01-01','2026-07-31')]
d=pd.read_csv(R/'daily_pressure_theory_and_residual.csv',parse_dates=['date']).set_index('date').sort_index()
calendar=d.T_MEAN.reindex(pd.date_range(d.index.min(),d.index.max(),freq='D'))
for width in wins:
 s=calendar.rolling(width,min_periods=math.ceil(width*7/30)).mean()
 for lag in lags:d[f'T_{width}_{lag}']=s.shift(lag).reindex(d.index)
cols=[f'T_{w}_{l}' for w in wins for l in lags]
d.to_csv(R/'daily_temperature_windows.csv',index_label='date')
curves=[];reg=[];frames=[];samples={}
for name,start,end in periods:
 z=d.loc[start:end].dropna(subset=['measured_minus_theory']+cols).copy()
 samples[name]=z
 for width in wins:
  for lag in lags:
   t=z[f'T_{width}_{lag}'];y=z.measured_minus_theory
   curves.append({'period':name,'start':start,'end':end,'n_dates':len(z),'first_date':z.index.min().strftime('%Y-%m-%d'),'last_date':z.index.max().strftime('%Y-%m-%d'),'width_days':width,'min_observed_dates':math.ceil(width*7/30),'lag_days_after_window_end':lag,'nominal_window_center_lag_days':lag+(width-1)/2,'pearson_r':t.corr(y)})
 t=z.T_30_30.to_numpy();y=z.measured_minus_theory.to_numpy();slope,intercept=np.polyfit(t,y,1)
 reg.append({'period':name,'n_dates':len(z),'nominal_window_days':30,'lag_days_after_window_end':30,'r':np.corrcoef(t,y)[0,1],'slope_pixel_per_C':slope,'intercept_pixel':intercept,'T_min_C':t.min(),'T_max_C':t.max()})
 for date,row in z.iterrows():frames.append({'period':name,'date':date,'residual_y_pix':row.measured_minus_theory,'T_30_30_C':row.T_30_30})
curves=pd.DataFrame(curves);curves.to_csv(R/'lag_correlations_common_sample.csv',index=False)
reg=pd.DataFrame(reg);reg.to_csv(R/'example_linear_fits.csv',index=False)
pd.DataFrame(frames).to_csv(R/'common_date_samples.csv',index=False)

train=samples['20C 2025'];test=samples['20C 2026'];a,b=np.polyfit(train.T_30_30,train.measured_minus_theory,1)
testerr=test.measured_minus_theory-(a*test.T_30_30+b)
rms=np.sqrt(np.mean(testerr**2));bias=testerr.mean()
r2=1-np.sum(testerr**2)/np.sum((test.measured_minus_theory-test.measured_minus_theory.mean())**2)
pd.DataFrame([{'training':'2025','test':'2026','temperature_width_days':30,'delay_after_window_days':30,'n_train':len(train),'n_test':len(test),'training_slope':a,'training_intercept':b,'test_mean_residual_pixel':bias,'test_rms_pixel':rms,'test_R2_against_test_mean':r2}]).to_csv(R/'year_holdout_2025_to_2026.csv',index=False)
# A diagnostic for shared annual structure; it is not used to alter the plotted data.
season=[]
for label,year in [('20C 2025',2025),('20C 2026',2026)]:
 z=samples[label];t=(z.index-pd.Timestamp(f'{year}-01-01')).total_seconds()/86400
 X=np.column_stack([np.ones(len(z)),np.sin(2*np.pi*t/365.25),np.cos(2*np.pi*t/365.25)])
 xx=z.T_30_30.to_numpy();yy=z.measured_minus_theory.to_numpy();xr=xx-X@np.linalg.lstsq(X,xx,rcond=None)[0];yr=yy-X@np.linalg.lstsq(X,yy,rcond=None)[0]
 season.append({'period':label,'n_dates':len(z),'raw_r':np.corrcoef(xx,yy)[0,1],'annual_harmonic_removed_r':np.corrcoef(xr,yr)[0,1],'temperature_remaining_std_fraction':np.std(xr)/np.std(xx)})
pd.DataFrame(season).to_csv(R/'seasonal_harmonic_sensitivity.csv',index=False)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'ps.fonttype':42,'savefig.dpi':240})
fig,axes=plt.subplots(3,2,figsize=(10.2,9.3),sharex=True,sharey=True,layout='constrained')
colors={15:'#0072B2',30:'#D55E00',60:'#009E73'};names=['20C early','19C','21C','20C 2025-26','20C 2025','20C 2026']
titles=['20 °C: Aug 2023 – Apr 2024','19 °C: Apr – Aug 2024','21 °C: Aug – Dec 2024','20 °C: 2025–2026','20 °C: 2025','20 °C: 2026 (partial year)']
for i,(ax,name,title) in enumerate(zip(axes.flat,names,titles)):
 q=curves[curves.period==name]
 for width in wins:
  t=q[q.width_days==width];ax.plot(t.nominal_window_center_lag_days,t.pearson_r,marker='o',markersize=3.7,lw=1.3,color=colors[width],label=f'{width}-day mean')
 ax.axhline(0,color='.55',lw=.6);ax.grid(alpha=.18);ax.set_ylim(-1.06,1.06);ax.set_title(f'({chr(97+i)}) {title}',loc='left',fontsize=9.2,fontweight='bold');ax.text(.03,.95,f'N = {len(samples[name])} dates',transform=ax.transAxes,va='top',fontsize=8)
 if i%2==0:ax.set_ylabel('Pearson $r$')
 if i>=4:ax.set_xlabel('Nominal mean-window centre age [days]')
axes[0,1].legend(loc='upper right',fontsize=7.2,frameon=True)
for ext in ('pdf','png'):fig.savefig(R/f'roi3_lag_by_temperature_setpoint.{ext}',bbox_inches='tight')
plt.close(fig)

fig,(ax,bx)=plt.subplots(2,1,figsize=(9.4,7),layout='constrained')
for z,lab,c in [(train,'2025 (fit)','#0072B2'),(test,'2026 (held out)','#D55E00')]:
 ax.scatter(z.T_30_30,z.measured_minus_theory,s=18,alpha=.63,lw=0,color=c,label=f'{lab}; N={len(z)}',rasterized=True)
 lo,hi=z.T_30_30.min(),z.T_30_30.max();x=np.linspace(lo,hi,80);aa,bb=np.polyfit(z.T_30_30,z.measured_minus_theory,1);ax.plot(x,aa*x+bb,color=c,lw=1.4)
ax.set(xlabel='Lagged outdoor temperature [°C]',ylabel=r'$dy-dy_P$ [pixel]');ax.set_title('(a) 30-day mean, window ends 30 days earlier',loc='left',fontweight='bold',fontsize=10);ax.legend(fontsize=8,loc='upper right');ax.grid(alpha=.2)
for z,lab,c in [(train,'2025 (fit)','#0072B2'),(test,'2026 (held out)','#D55E00')]:
 err=z.measured_minus_theory-(a*z.T_30_30+b);bx.scatter(z.index,err,s=16,alpha=.65,lw=0,color=c,label=lab,rasterized=True)
bx.axhline(0,color='.35',lw=.7);bx.grid(alpha=.2);bx.set(ylabel='Residual to 2025 fit [pixel]',xlabel='Observation-date directory');bx.set_title('(b) 2025 relation applied to 2026',loc='left',fontweight='bold',fontsize=10);bx.text(.03,.08,f'2026 mean = {bias:+.3f} pixel; RMS = {rms:.3f} pixel',transform=bx.transAxes,fontsize=8,bbox=dict(fc='white',ec='none',alpha=.9));bx.xaxis.set_major_locator(md.MonthLocator(interval=3));bx.xaxis.set_major_formatter(md.DateFormatter('%Y-%m'))
for ext in ('pdf','png'):fig.savefig(R/f'roi3_temperature_relation_year_holdout.{ext}',bbox_inches='tight')
plt.close(fig)
print(reg.to_string(index=False));print('\n2025 -> 2026: bias',bias,'RMS',rms,'R2',r2);print('\nseasonal sensitivity',season)
