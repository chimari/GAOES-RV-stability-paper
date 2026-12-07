from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
R=Path(__file__).resolve().parent
g=pd.read_csv(R/'data/aperture_frame_medians.csv',dtype={'date':str,'frame':str})
p=pd.read_csv(R/'data/GAOES_604_pairs.csv',dtype={'date':str,'frame':str})
assert len(p)==604 and len(g)==15*604
dates=sorted(p.date.unique());rng=np.random.default_rng(20261203);draws=rng.integers(0,len(dates),size=(5000,len(dates)));groups=[];slopes=[];md=[]
for ap,z in g.groupby('aperture'):
 z=z.dropna(subset=['delta_pressure_hPa','velocity_median_ms','theory_median_ms','line_wavelength_median_A']).copy();z['pp']=z.delta_pressure_hPa**2;z['py']=z.delta_pressure_hPa*z.velocity_median_ms;z['pt']=z.delta_pressure_hPa*z.theory_median_ms
 q=z.groupby('date')[['pp','py','pt']].sum().reindex(dates,fill_value=0.0).to_numpy();total=q.sum(axis=0);obs=total[1]/total[0];model=total[2]/total[0];resampled=q[draws].sum(axis=1);bobs=resampled[:,1]/resampled[:,0];bmod=resampled[:,2]/resampled[:,0];bdiff=bobs-bmod
 low,hi=np.quantile(bobs,[.025,.975]);dl,dh=np.quantile(bdiff,[.025,.975])
 groups.append({'aperture':ap,'air_wavelength_median_A':z.line_wavelength_median_A.median(),'n_frame_pairs':len(z),'n_date_directories':z.date.nunique(),'median_matched_lines':z.line_count.median(),'observed_ms_per_hPa':obs,'observed_bootstrap_low':low,'observed_bootstrap_high':hi,'filippenko_theory_ms_per_hPa':model,'observed_minus_theory_ms_per_hPa':obs-model,'difference_bootstrap_low':dl,'difference_bootstrap_high':dh})
 slopes.append(bobs);md.append(bdiff)
o=pd.DataFrame(groups).sort_values('air_wavelength_median_A');o.to_csv(R/'data/pressure_coefficient_by_wavelength.csv',index=False)
# Same resampled date draws in all apertures: retain joint correlations for follow-up.
np.savez_compressed(R/'data/bootstrap_coefficients.npz',apertures=np.array(sorted(g.aperture.unique())),observed=np.array(slopes),difference=np.array(md))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9.5,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'savefig.dpi':250})
fig,(a,b)=plt.subplots(2,1,figsize=(9.3,7),sharex=True,layout='constrained',gridspec_kw={'height_ratios':[1.2,1]})
fig.suptitle('ThAr pressure response and air refractivity',fontsize=10.5,fontweight='bold')
x=o.air_wavelength_median_A; y=o.observed_ms_per_hPa;t=o.filippenko_theory_ms_per_hPa; dif=o.observed_minus_theory_ms_per_hPa
err=np.vstack((y-o.observed_bootstrap_low,o.observed_bootstrap_high-y));derr=np.vstack((dif-o.difference_bootstrap_low,o.difference_bootstrap_high-dif))
a.errorbar(x,y,yerr=err,fmt='o',color='#356b94',elinewidth=1,capsize=2.5,ms=4.3,label='Measured; 95% date bootstrap');a.plot(x,t,'--',color='#d16b29',lw=1.6,label='Filippenko (1982), assumed RH = 50%');a.set_ylabel('Pressure coefficient\n[m s$^{-1}$ hPa$^{-1}$]');a.set_title('(a) Measured and predicted response',loc='left',fontsize=9.5,fontweight='bold');a.legend(loc='lower right',fontsize=8,framealpha=.95)
a.text(.02,.96,'604 frame pairs / 331 dates\nAssumed fixed RH = 50%; dry-air line overlaps',transform=a.transAxes,va='top',fontsize=8.3,bbox=dict(fc='white',ec='none',alpha=.9,pad=2))
b.errorbar(x,dif,yerr=derr,fmt='o',color='#356b94',elinewidth=1,capsize=2.5,ms=4.3);b.axhline(0,color='.4',lw=.9);b.set_ylabel('Measured − theory\n[m s$^{-1}$ hPa$^{-1}$]');b.set_xlabel('Median line air wavelength per aperture [Å]');b.set_title('(b) Difference from theory',loc='left',fontsize=9.5,fontweight='bold')
for ax in (a,b):ax.grid(alpha=.17);ax.set_axisbelow(True);ax.set_xlim(5150,5935)
a.set_ylim(-100,-74);b.set_ylim(-15,4)
top=a.secondary_xaxis('top');top.set_xticks(x);top.set_xticklabels([str(v) for v in o.aperture],fontsize=7);top.set_xlabel('IRAF aperture',fontsize=8)
for ext in ('pdf','png'):fig.savefig(R/'figures'/f'thar_pressure_coefficient_humidity50_vs_wavelength_aperture.{ext}')
print(o.to_string(index=False))
