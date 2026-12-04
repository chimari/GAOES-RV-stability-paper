#!/usr/bin/env python3
"""Same selected ThAr spectra with RH50% theoretical predictions."""
from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from theory import refractive_index_dry,measured_velocity,humid_velocity,C
R=Path(__file__).resolve().parent
lines=[(1,5905.5707),(7,5557.0454),(15,5205.1522)]
m=pd.read_csv(R/'selected_lines_recalculated.csv',dtype={'date':str,'reference_id':str,'target_id':str});m.target_id=m.target_id.str.zfill(8)
p=pd.read_csv(R/'pairs_and_cross_validation.csv',dtype={'date':str,'frame':str});p.frame=p.frame.str.zfill(8)
p=p[['date','frame','pressure_mean_hPa','reference_pressure_mean_hPa','nominal_room_C']]
m=m.merge(p,left_on=['date','target_id'],right_on=['date','frame'],how='left',validate='many_to_one',sort=False)
if m.pressure_mean_hPa.isna().any():raise RuntimeError('Missing pressure data')
if not np.allclose(m.dp_hPa,m.pressure_mean_hPa-m.reference_pressure_mean_hPa,atol=1e-8):raise RuntimeError('Pressure mismatch')
w=m.lab_A.to_numpy();vac=w*refractive_index_dry(w,1013.25,15);t=m.nominal_room_C.to_numpy();p0=m.reference_pressure_mean_hPa.to_numpy();p1=m.pressure_mean_hPa.to_numpy()
dry=measured_velocity(vac,p0,p1,t);wet=humid_velocity(vac,p0,p1,t,.5,.5)
if not np.allclose(dry,m.pred_theory_ms,atol=1e-7,rtol=0):raise RuntimeError('Dry prediction does not match original')
m['pred_theory_rh50_ms']=wet;m['residual_theory_rh50_ms']=m.raw_shift_ms-wet;m['rh50_minus_dry_prediction_ms']=wet-dry
m.to_csv(R/'line_measurements_humidity50.csv',index=False)
z=np.load(R/'selected_profiles_recalculated.npz');v=z['velocity_kms'];arrays={'velocity_kms':v};rows=[]
rms=lambda x:float(np.sqrt(np.nanmean(np.asarray(x)**2)))
for ap,w in lines:
 key=f'ap{ap}_{w:.4f}';q=m[(m.aperture==ap)&np.isclose(m.lab_A,w,atol=1e-5)].reset_index(drop=True);dry_profiles=z[key+'_theory'];n=len(q)
 if n!=len(dry_profiles):raise RuntimeError('Rows and profiles mismatch')
 for name in ('refs','none','2d'):arrays[key+'_'+name]=z[key+'_'+name]
 # Existing dry-corrected profiles came from the original 1D spectra. Apply
 # only the tiny difference in predicted shift, retaining their original extraction.
 difference=q.rh50_minus_dry_prediction_ms.to_numpy()
 arrays[key+'_theory']=np.stack([np.interp(v+dv/1000,v,row,left=np.nan,right=np.nan) for row,dv in zip(dry_profiles,difference)])
 rows.append({'aperture':ap,'air_A':w,'pairs':n,'nights':q.date.nunique(),'rms_uncorrected_ms':rms(q.raw_shift_ms),'rms_2d_ms':rms(q.residual_2d_rebuilt_ms),'rms_theory_dry_ms':rms(q.residual_theory_ms),'rms_theory_rh50_ms':rms(q.residual_theory_rh50_ms),'max_abs_prediction_change_ms':np.max(np.abs(difference))})
np.savez_compressed(R/'selected_profiles_humidity50.npz',**arrays);pd.DataFrame(rows).to_csv(R/'line_summary_humidity50.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'savefig.dpi':220})
for isdiff,output in [(False,'thar_lines_profile_overlay_humidity50'),(True,'thar_lines_profile_residual_humidity50')]:
 fig,axes=plt.subplots(3,3,figsize=(8.6,9.5),sharex=True,sharey=True,layout='constrained')
 for i,(ap,w) in enumerate(lines):
  key=f'ap{ap}_{w:.4f}';q=m[(m.aperture==ap)&np.isclose(m.lab_A,w,atol=1e-5)].reset_index(drop=True);ref=arrays[key+'_refs']
  for j,(mode,col) in enumerate([('none','raw_shift_ms'),('2d','residual_2d_rebuilt_ms'),('theory','residual_theory_rh50_ms')]):
   ax=axes[i,j];arr=arrays[key+'_'+mode];vals=arr-ref if isdiff else arr;segments=np.stack([np.broadcast_to(v,vals.shape),vals],axis=-1);colors=plt.get_cmap('turbo')(np.linspace(.05,.95,len(vals)));colors[:,3]=.04;ax.add_collection(LineCollection(segments,colors=colors,linewidths=.45,rasterized=True))
   if isdiff:ax.axhline(0,color='black',lw=1.2)
   else:ax.plot(v,np.nanmean(ref,axis=0),color='black',lw=1.5)
   ax.text(.97,.96,f'Centre RMS {rms(q[col]):.0f} m/s',transform=ax.transAxes,ha='right',va='top',fontsize=7.3,bbox=dict(fc='white',ec='none',alpha=.88,pad=1.5));ax.text(.03,.96,f'({chr(97+3*i+j)})',transform=ax.transAxes,va='top',fontweight='bold',fontsize=8)
   ax.axvline(0,color='.5',lw=.55,ls=':');ax.grid(alpha=.12,lw=.5);ax.set_axisbelow(True);ax.set_xlim(-7,7)
   k=float(np.median(q.disp_A_per_pixel/q.lab_A*C/1000));top=ax.secondary_xaxis('top',functions=(lambda vel,k=k:vel/k,lambda pix,k=k:pix*k));top.set_xticks([-4,-2,0,2,4]);top.tick_params(labelsize=7,pad=2)
   if j==1:top.set_xlabel('Equivalent detector Δy [pixel]',fontsize=7.5,labelpad=2)
   if i==0:ax.set_title(['No correction','2D: nearest ROI (extrapolated)','Refractivity theory (RH = 50%)'][j],fontsize=8.2,pad=29)
   if j==0:ax.set_ylabel(f'{w:.4f} Å  (N={len(q)})\n'+('Target − reference' if isdiff else 'Normalized flux'))
 fig.supxlabel('Velocity relative to nightly reference [km/s]',fontsize=9)
 axes[0,0].set_ylim((-.32,.32) if isdiff else (-.12,1.25))
 for ext in ('pdf','png'):fig.savefig(R/f'{output}.{ext}')
 plt.close(fig)
