#!/usr/bin/env python3
"""Exploratory pressure-rate and residual analyses; no interpolation of pressure."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from scipy.stats import spearmanr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R=Path(__file__).resolve().parent
pairs=pd.read_csv(R/'pairs.csv',dtype={'date':str,'frame':str,'reference_id':str})
pairs.frame=pairs.frame.str.zfill(8);pairs.reference_id=pairs.reference_id.str.zfill(8)
assert len(pairs)==604 and pairs.date.nunique()==331
raw=pd.read_csv(R/'pressure_frames.csv.gz',dtype={'date_dir':str,'frame':str})
raw=raw[raw.status=='ok'].copy(); records=[]; midpoints={}
for row in raw.itertuples(index=False):
 try:
  j=json.loads(row.timing_and_weather_header_json); f=row.frame.replace('GRA','').replace('.fits','').zfill(8)
  midpoints[(str(row.date_dir),f)]=(float(j['MJD-STR'])+float(j['MJD-END']))/2
  for key,value in [('MJD-STR',row.out_pstr_hPa),('MJD-END',row.out_pend_hPa)]:
   mjd=float(j[key]); val=float(value)
   if np.isfinite(mjd) and np.isfinite(val) and 500<=val<=1100:records.append((str(row.date_dir),f,mjd,val))
 except (ValueError,KeyError,TypeError):pass
points=pd.DataFrame(records,columns=['date','frame','mjd','pressure']);bydate={d:g for d,g in points.groupby('date',sort=False)}

def rate(g,t,refs,half):
 # Remove all readings from the pair before calculating a local pressure slope.
 # Each unique timestamp is then equal weight, after median aggregation.
 v=g.loc[(~g.frame.isin(refs)) & (np.abs((g.mjd-t)*24)<=half)].groupby('mjd',as_index=False).pressure.median()
 x=(v.mjd.to_numpy()-t)*24; y=v.pressure.to_numpy()
 if len(x)<4 or not (np.any(x<0) and np.any(x>0)) or np.ptp(x)<half/3:return (np.nan,len(x),np.nan)
 return (float(np.dot(x-x.mean(),y-y.mean())/np.dot(x-x.mean(),x-x.mean())),len(x),float(np.ptp(x)))
rows=[]
for a in pairs.itertuples(index=False):
 g=bydate.get(a.date)
 row={}
 if g is not None:
  for half,tag in [(1.,'60m'),(.5,'30m')]:
   for tm,which in [(midpoints[(a.date,a.frame)],'target'),(midpoints[(a.date,a.reference_id)],'reference')]:
    val,n,span=rate(g,tm,{a.frame,a.reference_id},half)
    row[f'rate_{which}_{tag}_hPa_hr']=val;row[f'n_{which}_{tag}']=n;row[f'span_{which}_{tag}_hr']=span
 rows.append(row)
p=pd.concat([pairs.reset_index(drop=True),pd.DataFrame(rows)],axis=1)
p['target_mid_mjd_from_endpoints']=[midpoints[(a.date,a.frame)] for a in pairs.itertuples(index=False)]
p['reference_mid_mjd_from_endpoints']=[midpoints[(a.date,a.reference_id)] for a in pairs.itertuples(index=False)]
for tag in ['60m','30m']:p[f'rate_difference_{tag}_hPa_hr']=p[f'rate_target_{tag}_hPa_hr']-p[f'rate_reference_{tag}_hPa_hr']
p.to_csv(R/'pairs_pressure_rate.csv',index=False)

def weights(ds,kind):
 if kind=='pair':return np.ones(len(ds))
 return 1/pd.Series(ds).map(pd.Series(ds).value_counts()).to_numpy()
def fit(x,y,w):
 sw=np.sqrt(w);return np.linalg.lstsq(x*sw[:,None],y*sw,rcond=None)[0]
def rms(x):return float(np.sqrt(np.mean(np.asarray(x)**2)))
def fit_summary(q,tag,kind,boots=3000):
 ds=q.date.to_numpy();xx=q[['delta_pressure_hPa',f'rate_difference_{tag}_hPa_hr']].to_numpy();x=np.column_stack([np.ones(len(q)),xx]);y=q.residual_ms.to_numpy();ww=weights(ds,kind);c=fit(x,y,ww);gs=[np.flatnonzero(ds==d) for d in np.unique(ds)];rng=np.random.default_rng(20261204);boot=[]
 for _ in range(boots):
  sampled=rng.integers(0,len(gs),len(gs));ix=np.concatenate([gs[k] for k in sampled]);w=weights(ds[ix],kind) if kind=='pair' else np.concatenate([np.full(len(gs[k]),1/len(gs[k])) for k in sampled]);boot.append(fit(x[ix],y[ix],w))
 ci=np.quantile(boot,[.025,.975],axis=0)
 return {'window':tag,'weight':kind,'pairs':len(q),'dates':len(gs),'rate_coef_ms_per_hPa_per_hr':c[2],'rate_ci_low':ci[0,2],'rate_ci_high':ci[1,2],'pressure_coef_ms_per_hPa':c[1],'intercept_ms':c[0]}

def cv_summary(q,tag,kind):
 ds=q.date.to_numpy();y=q.residual_ms.to_numpy();dp=q.delta_pressure_hPa.to_numpy();rate=q[f'rate_difference_{tag}_hPa_hr'].to_numpy();X0=np.column_stack([np.ones(len(q)),dp]);X1=np.column_stack([np.ones(len(q)),dp,rate]);o=np.full(len(q),np.nan);n=np.full(len(q),np.nan)
 for tr,te in GroupKFold(5).split(X0,groups=ds):
  w=weights(ds[tr],kind);o[te]=y[te]-X0[te]@fit(X0[tr],y[tr],w);n[te]=y[te]-X1[te]@fit(X1[tr],y[tr],w)
 means=pd.DataFrame({'date':ds,'old':o**2,'new':n**2}).groupby('date').mean();return {'window':tag,'weight':kind,'pairs':len(q),'dates':len(means),'rms_pressure_pair':rms(o),'rms_pressure_rate_pair':rms(n),'rms_pressure_date':float(np.sqrt(means.old.mean())),'rms_pressure_rate_date':float(np.sqrt(means.new.mean()))}

summ=[];cv=[]
for tag in ['60m','30m']:
 q=p.dropna(subset=[f'rate_difference_{tag}_hPa_hr']).copy()
 for kind in ['pair','date']:
  summ.append(fit_summary(q,tag,kind));cv.append(cv_summary(q,tag,kind))
pd.DataFrame(summ).to_csv(R/'rate_fit_summary.csv',index=False);pd.DataFrame(cv).to_csv(R/'rate_cv_summary.csv',index=False)

# Residual spread versus |delta P|: report absolute RMS about zero and centered
# scatter separately; empirical linear pressure correction is only descriptive.
P=p.delta_pressure_hPa.to_numpy();Y=p.residual_ms.to_numpy();beta=np.dot(P,Y)/np.dot(P,P)
p['resid_after_empirical_dp']=Y-beta*P
edges=[0,.5,1,2,4,np.inf];p['abs_dp_bin']=pd.cut(np.abs(P),edges,right=False,include_lowest=True)
out=[]
for b,g in p.groupby('abs_dp_bin',observed=True):
 y=g.residual_ms.to_numpy();z=g.resid_after_empirical_dp.to_numpy();date_sq=g.assign(sq=y*y).groupby('date').sq.mean()
 out.append({'bin':str(b),'pairs':len(g),'dates':g.date.nunique(),'median_abs_deltaP_hPa':g.delta_pressure_hPa.abs().median(),'mean_residual_ms':np.mean(y),'rms_theory_ms':rms(y),'centered_std_theory_ms':float(np.std(y,ddof=0)),'date_weighted_rms_theory_ms':float(np.sqrt(date_sq.mean())),'rms_empirical_fitted_in_sample_ms':rms(z)})
pd.DataFrame(out).to_csv(R/'pressure_bins.csv',index=False)
print('valid rates',pd.DataFrame(summ).to_string(index=False));print('CV',pd.DataFrame(cv).to_string(index=False));print('bins',pd.DataFrame(out).to_string(index=False));print('Spearman |P| vs abs residual',spearmanr(np.abs(P),np.abs(Y)))
fig,ax=plt.subplots(1,2,figsize=(10,4.2),layout='constrained');q=p.dropna(subset=['rate_difference_60m_hPa_hr']);ax[0].scatter(q.rate_difference_60m_hPa_hr,q.residual_ms,s=12,alpha=.35,color='#397ca6',rasterized=True);ax[0].axhline(0,lw=.7,color='gray');ax[0].set(xlabel='Target − reference local pressure slope [hPa h$^{-1}$]',ylabel='Theory-corrected residual [m s$^{-1}$]',title=f'(a) ±60 min, {len(q)} pairs / {q.date.nunique()} dates');ax[1].scatter(np.abs(P),Y,s=12,alpha=.35,color='#397ca6',rasterized=True);ax[1].axhline(0,lw=.7,color='gray');ax[1].set(xlabel='|Target − reference pressure| [hPa]',ylabel='Theory-corrected residual [m s$^{-1}$]',title='(b) 604 pairs / 331 dates');
for a in ax:a.grid(alpha=.2)
for ext in ['pdf','png']:fig.savefig(R/f'pressure_rate_and_residual.{ext}',dpi=180)
