#!/usr/bin/env python3
"""Within-date 2D ROI pressure coefficients and paired date-bootstrap contrasts."""
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import Normalize
R=Path(__file__).resolve().parent
bounds={0:(100,399,200,499),1:(1800,2099,400,699),2:(100,399,3300,3599),3:(1800,2099,3100,3399),4:(700,999,1800,2099),5:(1200,1499,1800,2099)}
d=pd.read_csv(R/'all_roi_measurements_with_selection.csv',dtype={'date':str});d=d[d.use_global].copy();d.date=d.date.str.replace('/','',regex=False)
assert len(d)==1318*6 and d.frame.nunique()==1318
rows=[]
for (date,roi),g in d.groupby(['date','roi']):
 x=g.P_MEAN.to_numpy(float);y=g.dy_abs.to_numpy(float);t=g.mjd.to_numpy(float)
 if len(g)<2 or np.ptp(x)<.3 or np.ptp(t)*24>12:continue
 x=x-x.mean();y=y-y.mean();rows.append({'date':date,'roi':int(roi),'n_frames':len(g),'pressure_span_hPa':np.ptp(g.P_MEAN),'time_span_h':np.ptp(t)*24,'cov':np.mean(x*y),'var':np.mean(x*x)})
z=pd.DataFrame(rows);nights=z.groupby('date').roi.nunique();assert (nights==6).all();z.to_csv(R/'per_date_pressure_statistics.csv',index=False)
dates=sorted(z.date.unique());A=z.pivot(index='date',columns='roi',values='cov').loc[dates].to_numpy();B=z.pivot(index='date',columns='roi',values='var').loc[dates].to_numpy();assert np.allclose(B,B[:,[0]])
beta=A.sum(axis=0)/B.sum(axis=0);rng=np.random.default_rng(20261204);ix=rng.integers(0,len(dates),size=(5000,len(dates)));boots=A[ix].sum(axis=1)/B[ix].sum(axis=1);lower,upper=np.quantile(boots,[.025,.975],axis=0);diff=beta-beta[3];diffboots=boots-boots[:,[3]];lo,hi=np.quantile(diffboots,[.025,.975],axis=0)
result=[]
for i in range(6):
 x0,x1,y0,y1=bounds[i];result.append({'roi':i,'raw_x_center_pixel':(x0+x1)/2,'raw_y_center_pixel':(y0+y1)/2,'eligible_dates':len(dates),'eligible_frames':int(z[z.roi==i].n_frames.sum()),'coefficient_pixel_per_hPa':beta[i],'ci95_low':lower[i],'ci95_high':upper[i],'difference_vs_roi3_pixel_per_hPa':diff[i],'difference_ci95_low':lo[i],'difference_ci95_high':hi[i]})
summary=pd.DataFrame(result);summary.to_csv(R/'roi_pressure_coefficients.csv',index=False)
# Sensitivity by year and prominent date; these are descriptive, not per-date slopes.
sub=[]
for label,mask in [('all',np.ones(len(dates),bool)),('exclude_20260206',np.array([d!='20260206' for d in dates]))]+[(str(y),np.array([d.startswith(str(y)) for d in dates])) for y in range(2023,2027)]:
 if not mask.any():continue
 b=A[mask].sum(axis=0)/B[mask].sum(axis=0)
 for i in range(6):sub.append({'sample':label,'roi':i,'dates':int(mask.sum()),'coefficient_pixel_per_hPa':b[i]})
pd.DataFrame(sub).to_csv(R/'roi_pressure_coefficients_sensitivity.csv',index=False)
ref=pd.read_csv(R/'roi3_reference_lines_and_dispersion.csv');theory=float(ref.theory_dy_pixel_per_hPa.median());print('318 dates?',len(dates),'accepted frames',int(z[z.roi==0].n_frames.sum()));print(summary.to_string(index=False));print('ROI3 assumed-condition theory (ROI3 reference lines only)',theory,'ratio',beta[3]/theory);print(pd.DataFrame(sub).pivot(index='sample',columns='roi',values='coefficient_pixel_per_hPa').to_string())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42});fig,axes=plt.subplots(1,2,figsize=(10.0,4.5),layout='constrained',gridspec_kw={'width_ratios':[1.1,1]});ax=axes[0]
norm=Normalize(vmin=.064,vmax=.077);cmap=plt.get_cmap('viridis')
for i,(x0,x1,y0,y1) in bounds.items():
 ax.add_patch(Rectangle((x0,y0),x1-x0+1,y1-y0+1,facecolor=cmap(norm(beta[i])),edgecolor='black',lw=.8));ax.text((x0+x1)/2,(y0+y1)/2,f'{i}\n{beta[i]:.4f}',ha='center',va='center',color='white' if norm(beta[i])<.6 else 'black',fontsize=8,fontweight='bold')
ax.set(xlim=(0,2300),ylim=(4100,0),xlabel='Raw detector x [pixel]',ylabel='Raw detector y [pixel]',title='(a) Within-date pressure coefficients');ax.set_aspect('equal');cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),ax=ax,pad=.03,shrink=.8);cb.set_label(r'$dy$ coefficient [pixel hPa$^{-1}$]')
ax=axes[1];pos=np.arange(6);ax.errorbar(pos,diff,yerr=[diff-lo,hi-diff],fmt='o',capsize=3,color='#326c95',elinewidth=1.1);ax.axhline(0,color='0.4',lw=.8);ax.set_xticks(pos,[f'ROI {i}' for i in range(6)]);ax.tick_params(axis='x',rotation=35);ax.set(ylabel='Coefficient minus ROI 3 [pixel hPa$^{-1}$]',title='(b) Paired date-bootstrap differences');ax.grid(alpha=.2,axis='y')
for ext in ('pdf','png'):fig.savefig(R/f'roi_pressure_coefficient_spatial.{ext}',dpi=220)
