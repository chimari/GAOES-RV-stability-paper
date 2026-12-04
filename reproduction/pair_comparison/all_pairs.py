from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from theory import refractive_index_humid,humid_velocity,C
R=Path(__file__).resolve().parent; D=R/'data'
p=pd.read_csv(D/'pairs.csv',dtype={'date':str,'frame':str,'reference_id':str})
p.frame=p.frame.str.zfill(8);p.reference_id=p.reference_id.str.zfill(8)
e=pd.read_csv(D/'roi_data.csv');e['id']=e.frame.str.extract(r'GRA(\d+)'); e=e[e.roi==3].set_index('id');assert e.index.is_unique
ref=pd.read_csv(D/'roi3_reference_lines.csv');wave=ref.wave_air_A.to_numpy();vac=ref.wave_vac_A.to_numpy();disp=ref.dispersion_A_per_pixel.to_numpy()
rows=[]
for _,a in p.iterrows():
 if a.frame not in e.index or a.reference_id not in e.index:continue
 f=e.loc[a.frame];b=e.loc[a.reference_id]
 if not(f.use_global and b.use_global):continue
 dy=f.dy_abs-b.dy_abs
 v=humid_velocity(vac,a.reference_pressure_mean_hPa,a.pressure_mean_hPa,a.nominal_room_C,.5,.5)
 pred=float(np.median(wave*(refractive_index_humid(vac,a.reference_pressure_mean_hPa,a.nominal_room_C,.5)/refractive_index_humid(vac,a.pressure_mean_hPa,a.nominal_room_C,.5)-1)/disp))
 rows.append({'date':a.date,'reference_id':a.reference_id,'frame':a.frame,'elapsed_hours':a.elapsed_hours,'delta_pressure_hPa':a.delta_pressure_hPa,'delta_outdoor_temperature_C':a.dT_out_C,'residual_1d_ms':a.residual_ms,'delta_dy_roi3_pix':dy,'predicted_delta_dy_roi3_pix':pred,'residual_2d_roi3_approx_ms':float(np.median(dy*disp/wave*C-v))})
d=pd.DataFrame(rows); assert len(d)==604 and np.isfinite(d.select_dtypes('number')).all().all();d.to_csv(R/'all_pairs_1d_2d_comparison.csv',index=False)
x=d.residual_2d_roi3_approx_ms.to_numpy();y=d.residual_1d_ms.to_numpy();corr=np.corrcoef(x,y)[0,1];slope,intercept=np.polyfit(x,y,1);diff=y-x
rng=np.random.default_rng(20261203);clusters=[g.index.to_numpy() for _,g in d.groupby('date')]; n=len(clusters);bt=[]
for j in range(3000):
 idx=np.concatenate([clusters[k] for k in rng.integers(0,n,n)]);a=x[idx];b=y[idx];bt.append([np.corrcoef(a,b)[0,1],np.polyfit(a,b,1)[0],np.sqrt(np.mean((a-b)**2))])
ci=np.quantile(bt,[.025,.975],axis=0)
print('pairs',len(d),'nights',n,'r',corr,'r95',ci[:,0],'slope',slope,'slope95',ci[:,1],'intercept',intercept,'diff RMS',np.sqrt(np.mean(diff**2)),'diff CI',ci[:,2],'median',np.median(diff))
print('2d RMS',np.sqrt(np.mean(x*x)),'1d RMS',np.sqrt(np.mean(y*y)))
fig,axs=plt.subplots(1,2,figsize=(10,4.3),layout='constrained');ax=axs[0];ax.scatter(x,y,s=12,c='#477ba6',alpha=.32,edgecolor='none',label='All pairs')
for day,col in [('20230802','#d1495b'),('20231121','#ed942e'),('20260228','#824ead')]:
 z=d[d.date==day];ax.scatter(z.residual_2d_roi3_approx_ms,z.residual_1d_ms,s=32,c=col,label=day,zorder=4)
lims=[min(-250,float(min(x.min(),y.min()))-10),max(250,float(max(x.max(),y.max()))+10)];ax.plot(lims,lims,'--',lw=1,color='.4',label='1:1');ax.set(xlim=lims,ylim=lims,xlabel='2D ROI 3 pressure-corrected shift [m/s; approximate]',ylabel='1D pressure-corrected residual [m/s]',title=f'(a) Matched pairs: $r$ = {corr:.2f}, N = {len(d)}');ax.legend(fontsize=7,loc='upper left');ax.grid(alpha=.18)
ax=axs[1];ax.hist(diff,bins=35,color='#6389a5',edgecolor='white');ax.axvline(0,color='.3',ls='--');ax.set(xlabel='1D residual − approximate 2D residual [m/s]',ylabel='Number of frame pairs',title=f'(b) Difference: RMS = {np.sqrt(np.mean(diff**2)):.1f} m/s');ax.grid(alpha=.18,axis='y')
fig.savefig(R/'all_pairs_1d_2d_comparison.pdf',bbox_inches='tight');fig.savefig(R/'all_pairs_1d_2d_comparison.png',dpi=160,bbox_inches='tight')
