#!/usr/bin/env python3
"""Produce 2D ThAr format/environment figures from the original globally selected table."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch
R=Path(__file__).resolve().parent
D=pd.read_csv(R/'data/all_roi_measurements_with_selection.csv');D=D[D.use_global].copy();D['utc']=pd.to_datetime(D.mjd,unit='D',origin='1858-11-17',utc=True);D['night_date']=pd.to_datetime(D.date,format='%Y/%m/%d')
assert len(D)==1318*6 and D.frame.nunique()==1318
assert not D.duplicated(['roi','frame']).any()
assert D[(D.roi==0)].P_MEAN.notna().sum()==1318
assert D[(D.roi==0)].T_MEAN.notna().sum()==1318
periods=[('2023–24\n20 °C','2023-08-01','2024-04-18'),('2024\n19 °C','2024-04-26','2024-08-06'),('2024\n21 °C','2024-08-07','2024-12-21'),('2025\n20 °C','2025-01-10','2025-12-31'),('2026\n20 °C','2026-01-01','2026-07-31')]
for name,start,end in periods:D.loc[D.night_date.between(start,end),'period']=name
colors=['#356b94','#d16b29','#008c70','#b45c89','#c47d00','#665b9f']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'savefig.dpi':250})
def shade(ax):
 for lo,hi,c in [('2024-04-26','2024-08-07','#cde3f3'),('2024-08-07','2024-12-22','#f9d9c2')]:ax.axvspan(pd.Timestamp(lo,tz='UTC'),pd.Timestamp(hi,tz='UTC'),fc=c,alpha=.60,lw=0,zorder=-3)
def save(fig,stem):
 for ext in ('pdf','png'):fig.savefig(R/f'{stem}.{ext}')
 plt.close(fig)
def title(ax,s):ax.set_title(s,loc='left',fontsize=9.5,fontweight='bold',pad=4)
# Format history: one row per accepted frame, never subtract period offsets.
fig,axs=plt.subplots(4,1,figsize=(10,8),sharex=True,layout='constrained',gridspec_kw={'height_ratios':[1.1,1.1,.8,.8]})
for roi in range(6):
 z=D[D.roi==roi].sort_values('mjd')
 for ax,col in zip(axs[:2],['dx_abs','dy_abs']):ax.scatter(z.utc,z[col],s=7,color=colors[roi],alpha=.72,lw=0,label=f'ROI {roi}',rasterized=True)
z=D[D.roi==0].sort_values('mjd');axs[2].scatter(z.utc,z.P_MEAN,s=7,color='#485765',alpha=.65,lw=0,rasterized=True);axs[3].scatter(z.utc,z.T_MEAN,s=7,color='#a75b33',alpha=.65,lw=0,rasterized=True)
for ax,ylab,lab in zip(axs,['$dx$ [pixel]','$dy$ [pixel]','OUT-P mean [hPa]','OUT-T mean [°C]'],['(a) Cross-dispersion drift','(b) Dispersion drift','(c) Outdoor pressure','(d) Outdoor temperature']):
 shade(ax);ax.set_ylabel(ylab);title(ax,lab);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
axs[0].legend(ncol=6,loc='lower right',fontsize=7.4,markerscale=1.5,handletextpad=.3,columnspacing=.8,framealpha=.9)
axs[2].legend(handles=[Patch(fc='#cde3f3',label='19 °C setting'),Patch(fc='#f9d9c2',label='21 °C setting')],loc='upper right',ncol=2,fontsize=7.5,framealpha=.9)
axs[-1].set_xlabel('Date (UTC)');axs[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=4));axs[-1].xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m',tz=mdates.UTC));axs[-1].set_xlim(pd.Timestamp('2023-07-15',tz='UTC'),pd.Timestamp('2026-08-15',tz='UTC'))
save(fig,'format_and_environment_full_period')
# Representative 2025 period. Each point is one accepted frame.
z=D[(D.roi==4)&D.night_date.between('2025-01-01','2025-05-31')].sort_values('mjd');z.to_csv(R/'representative_roi4_frames.csv',index=False)
fig=plt.figure(figsize=(11.2,7.7),layout='constrained');gs=fig.add_gridspec(4,4,width_ratios=[1,1,1,1]);left=[fig.add_subplot(gs[i,:2]) for i in range(4)];right=[fig.add_subplot(gs[0:2,2]),fig.add_subplot(gs[0:2,3]),fig.add_subplot(gs[2:4,2]),fig.add_subplot(gs[2:4,3])]
for k,(ax,col,ylab,c) in enumerate(zip(left,['dx_abs','dy_abs','P_MEAN','T_MEAN'],['$dx$ [pixel]','$dy$ [pixel]','OUT-P [hPa]','OUT-T [°C]'],['#356b94','#b45c89','#485765','#a75b33'])):
 ax.scatter(z.utc,z[col],s=12,c=c,alpha=.75,lw=0,rasterized=True);ax.set_ylabel(ylab);ax.grid(axis='y',alpha=.2);title(ax,f'({chr(97+k)})')
 if k<3:ax.tick_params(labelbottom=False)
 else:ax.set_xlabel('Date (UTC)');ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1));ax.xaxis.set_major_formatter(mdates.DateFormatter('%b',tz=mdates.UTC))
pairs=[('P_MEAN','dx_abs'),('T_MEAN','dx_abs'),('P_MEAN','dy_abs'),('T_MEAN','dy_abs')];records=[]
for k,(ax,(env,axis)) in enumerate(zip(right,pairs)):
 q=z[[env,axis,'date']].replace([np.inf,-np.inf],np.nan).dropna();r=q[env].corr(q[axis]);coef=np.polyfit(q[env],q[axis],1);records.append({'roi':4,'period_start':'2025-01-01','period_end':'2025-05-31','environment':env,'axis':axis,'n_frames':len(q),'n_dates':q.date.nunique(),'pearson_r':r,'slope':coef[0],'intercept':coef[1]})
 ax.scatter(q[env],q[axis],s=13,c='#356b94',alpha=.62,lw=0,rasterized=True);xx=np.linspace(q[env].min(),q[env].max(),100);ax.plot(xx,np.polyval(coef,xx),color='#c36c2d',lw=1.2)
 ax.set_xlabel('OUT-P mean [hPa]' if env=='P_MEAN' else 'OUT-T mean [°C]');ax.set_ylabel('$dx$ [pixel]' if axis=='dx_abs' else '$dy$ [pixel]');ax.grid(alpha=.18);title(ax,f'({chr(101+k)})');ax.text(.98,.98,f'$r$ = {r:+.2f}\n$N$ = {len(q)} frames',transform=ax.transAxes,ha='right',va='top',fontsize=8,bbox=dict(fc='white',ec='none',alpha=.88,pad=2))
fig.suptitle(f'ROI 4 · 2025 January–May · {len(z)} frames, {z.date.nunique()} dates',fontsize=10,fontweight='bold')
pd.DataFrame(records).to_csv(R/'representative_roi4_correlations.csv',index=False);save(fig,'representative_roi4_environment_correlations')
# Four pairwise frame-level Pearson coefficients in five operating intervals.
records=[]
for roi in range(6):
 for pname,start,end in periods:
  zz=D[(D.roi==roi)&(D.period==pname)]
  for env,axis in pairs:
   q=zz[[env,axis,'date']].replace([np.inf,-np.inf],np.nan).dropna();r=q[env].corr(q[axis]) if len(q)>=3 and q[env].std()>0 and q[axis].std()>0 else np.nan
   records.append({'roi':roi,'period':pname.replace('\n',' '),'start':start,'end':end,'environment':env,'axis':axis,'n_frames':len(q),'n_dates':q.date.nunique(),'pearson_r':r})
S=pd.DataFrame(records);S.to_csv(R/'all_roi_period_correlations.csv',index=False)
fig,axs=plt.subplots(2,2,figsize=(11.2,8.1),layout='constrained',sharex=True,sharey=True)
for k,(ax,(env,axis)) in enumerate(zip(axs.flat,pairs)):
 pnames=[p[0].replace('\n',' ') for p in periods];v=S[(S.environment==env)&(S.axis==axis)].pivot(index='roi',columns='period',values='pearson_r').reindex(index=range(6),columns=pnames);n=S[(S.environment==env)&(S.axis==axis)].pivot(index='roi',columns='period',values='n_frames').reindex(index=range(6),columns=pnames)
 im=ax.imshow(v,vmin=-1,vmax=1,cmap='RdBu_r',aspect='auto',interpolation='nearest');title(ax,f'({chr(97+k)}) {"dx" if axis=="dx_abs" else "dy"} vs {"OUT-P" if env=="P_MEAN" else "OUT-T"}');ax.set_yticks(range(6),[str(i) for i in range(6)]);ax.set_ylabel('ROI');ax.set_xticks(range(5),[p[0] for p in periods],fontsize=8);ax.tick_params(labelbottom=True)
 for i in range(6):
  for j in range(5):
   vv=v.iloc[i,j];ax.text(j,i,f'{vv:+.2f}\nN={n.iloc[i,j]}' if np.isfinite(vv) else '—',ha='center',va='center',fontsize=7.3,color='white' if np.isfinite(vv) and abs(vv)>.6 else 'black')
fig.colorbar(im,ax=axs,shrink=.85,pad=.02,label='Frame-level Pearson $r$');save(fig,'all_roi_period_environment_correlations')
print('selected frames',D.frame.nunique(),'sample zoom frames',len(z),'dates',z.date.nunique());print(pd.DataFrame(records).groupby('period').first()[['n_frames','n_dates']].to_string());print(pd.read_csv(R/'representative_roi4_correlations.csv').to_string(index=False))
