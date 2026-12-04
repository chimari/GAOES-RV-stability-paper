#!/usr/bin/env python3
"""Retrospective endpoint bracketing using line-level first-reference shifts."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from theory import refractive_index_dry, humid_velocity
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
PAIRS=(ROOT/'inputs/pairs_pressure_rate.csv') if (ROOT/'inputs/pairs_pressure_rate.csv').exists() else BASE/'GAOES_pressure_rate_residual_midpoint/pairs_pressure_rate.csv'
NIGHTS=(ROOT/'inputs/nights') if (ROOT/'inputs/nights').exists() else BASE/'lib_inputs/summary_1d/nights'
d=pd.read_csv(PAIRS,dtype={'date':str,'frame':str,'reference_id':str})
rows=[];bad=[]
for date,g in d.groupby('date',sort=True):
 if len(g)<2: continue
 g=g.sort_values('target_mid_mjd_from_endpoints').copy(); t0=float(g.reference_mid_mjd_from_endpoints.iloc[0]);p0=float(g.reference_pressure_mean_hPa.iloc[0]);T=float(g.nominal_room_C.iloc[0]);last=g.iloc[-1]; t1=float(last.target_mid_mjd_from_endpoints);p1=float(last.pressure_mean_hPa);reference=str(last.reference_id); end=str(last.frame)
 if not (np.allclose(g.reference_mid_mjd_from_endpoints,t0) and np.allclose(g.reference_pressure_mean_hPa,p0) and g.reference_id.nunique()==1 and t1>t0): raise ValueError((date,'reference/time'))
 path=NIGHTS/date/'line_comparison.csv'
 if not path.is_file():bad.append((date,'missing line comparison'));continue
 z=pd.read_csv(path,dtype={'frame':str},usecols=['frame','aperture','lab_A','uncorrected_ms'])
 if z.duplicated(['frame','aperture','lab_A']).any(): raise ValueError((date,'duplicate lines'))
 e=z[z.frame==end][['aperture','lab_A','uncorrected_ms']].rename(columns={'uncorrected_ms':'v_end'})
 for _,mid in g.iloc[:-1].iterrows():
  tid=str(mid.frame);tm=float(mid.target_mid_mjd_from_endpoints);pm=float(mid.pressure_mean_hPa); a=(tm-t0)/(t1-t0)
  if not 0<a<1:bad.append((date,tid,'time outside endpoints'));continue
  m=z[z.frame==tid][['aperture','lab_A','uncorrected_ms']].rename(columns={'uncorrected_ms':'v_mid'});v=m.merge(e,on=['aperture','lab_A'],how='inner',validate='one_to_one').dropna()
  if len(v)<20:bad.append((date,tid,'too few common lines',len(v)));continue
  vac=v.lab_A.to_numpy()*refractive_index_dry(v.lab_A.to_numpy(),1013.25,15.)
  predm=humid_velocity(vac,p0,pm,T,.5,.5);prede=humid_velocity(vac,p0,p1,T,.5,.5)
  vm=v.v_mid.to_numpy();ve=v.v_end.to_numpy()
  raw=np.median(vm);theory=np.median(vm-predm);bracket=np.median(vm-a*ve);hybrid=np.median(vm-predm-a*(ve-prede))
  rows.append(dict(date=date,reference_id=reference,target_id=tid,end_id=end,t0_mjd=t0,tm_mjd=tm,t1_mjd=t1,alpha=a,p0_hpa=p0,pm_hpa=pm,p1_hpa=p1,pressure_interpolated_hpa=(1-a)*p0+a*p1,bracket_hours=(t1-t0)*24,elapsed_hours=(tm-t0)*24,lines=len(v),raw_ms=raw,theory_ms=theory,bracket_ms=bracket,hybrid_ms=hybrid))
res=pd.DataFrame(rows);res.to_csv(ROOT/'pseudo_stellar_thar_results.csv',index=False);pd.DataFrame(bad).to_csv(ROOT/'excluded.csv',index=False,header=False)
print('count',len(res),'nights',res.date.nunique(),'excluded',len(bad));cols=['raw_ms','theory_ms','bracket_ms','hybrid_ms']
def describe(z,label):
 out={'sample':label,'pairs':len(z),'dates':z.date.nunique()}
 for c in cols:
  out[c+'_pair_rms']=np.sqrt(np.mean(z[c]**2));out[c+'_date_rms']=np.sqrt(z.assign(sq=z[c]**2).groupby('date').sq.mean().mean());out[c+'_median']=z[c].median()
 return out
summary=[describe(res,'all'),describe(res[res.date!='20260206'],'without_20260206'),describe(res[(res.alpha>=.2)&(res.alpha<=.8)],'middle_20to80_percent'),describe(res[(res.date!='20260206')&(res.alpha>=.2)&(res.alpha<=.8)],'middle_20to80_without_20260206')]
for label,mask in [('0-2 h',res.bracket_hours<=2),('2-5 h',(res.bracket_hours>2)&(res.bracket_hours<=5)),('5-10 h',(res.bracket_hours>5)&(res.bracket_hours<=10)),('>10 h',res.bracket_hours>10)]:
 if mask.sum():summary.append(describe(res[mask],label))
out=pd.DataFrame(summary);out.to_csv(ROOT/'rms_summary.csv',index=False);print(out.to_string(index=False))
# Resample entire dates; paired date-weighted RMS differences, not a prospective test.
rng=np.random.default_rng(20261204);dates=sorted(res.date.unique());table=res.assign(**{c+'_sq':res[c]**2 for c in cols}).groupby('date')[[c+'_sq' for c in cols]].mean().reindex(dates).to_numpy(); boot=np.sqrt(table[rng.integers(0,len(dates),(5000,len(dates)))].mean(axis=1));obs=np.sqrt(table.mean(axis=0)); boots=[]
for i,j in [(1,2),(1,3),(2,3)]:
 q=boot[:,i]-boot[:,j];boots.append({'comparison':f'{cols[i]} minus {cols[j]}','date_rms_difference':obs[i]-obs[j],'ci025':np.quantile(q,.025),'ci975':np.quantile(q,.975)})
pd.DataFrame(boots).to_csv(ROOT/'paired_date_bootstrap.csv',index=False);print(pd.DataFrame(boots).to_string(index=False))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42});fig,(ax,bx)=plt.subplots(1,2,figsize=(10,4),layout='constrained');
for c,l,color in [('theory_ms','Pressure theory','#1875ad'),('bracket_ms','ThAr interpolation','#b86429'),('hybrid_ms','Pressure + residual','#388456')]:
 ax.scatter(res.bracket_hours,res[c],s=13,alpha=.35,label=l,color=color)
ax.text(.02,.98,'(a)',transform=ax.transAxes,va='top',ha='left',fontweight='bold',bbox=dict(facecolor='white',edgecolor='none',alpha=.8));ax.axhline(0,color='.3',lw=.6);ax.set(xlabel='First-to-last ThAr separation [h]',ylabel='Residual shift [m s$^{-1}$]');ax.legend(frameon=False,fontsize=8,loc='upper left',bbox_to_anchor=(.04,.97));ax.grid(alpha=.18)
labels=['All pairs','Equal dates','Equal dates,\nexcluding 2026-02-06']; xx=np.arange(3);width=.22
for j,(c,l,color) in enumerate([('theory_ms','Pressure theory','#1875ad'),('bracket_ms','ThAr interpolation','#b86429'),('hybrid_ms','Pressure + residual','#388456')]):
 vals=[out.iloc[0][c+'_pair_rms'],out.iloc[0][c+'_date_rms'],out.iloc[1][c+'_date_rms']];bx.bar(xx+(j-1)*width,vals,width=width,label=l,color=color)
 for x,v in zip(xx+(j-1)*width,vals):bx.text(x,v+.8,f'{v:.1f}',ha='center',fontsize=8)
bx.text(.02,.98,'(b)',transform=bx.transAxes,va='top',ha='left',fontweight='bold');bx.set_xticks(xx,labels);bx.set(ylabel='Zero-centered RMS [m s$^{-1}$]');bx.grid(axis='y',alpha=.18);bx.set_axisbelow(True)
for ext in ['pdf','png']:fig.savefig(ROOT/f'thar_bracket_validation.{ext}',dpi=180)
