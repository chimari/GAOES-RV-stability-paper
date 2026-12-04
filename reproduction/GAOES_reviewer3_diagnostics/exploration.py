from pathlib import Path
import numpy as np,pandas as pd
r=Path(__file__).resolve().parent;root=r.parent
p=pd.read_csv(r/'inputs/pairs_pressure_rate.csv');d=p.dropna(subset=['rate_difference_60m_hPa_hr','abs_deltaP_hPa','elapsed_hours','residual_ms']).copy();d['abs_rate']=d.rate_difference_60m_hPa_hr.abs(); d['sq']=d.residual_ms**2
# Date-weighted nonnegative-response OLS. Coefficients are descriptive, not causal.
def fit(z):
 X=np.column_stack([np.ones(len(z)),z.abs_deltaP_hPa,z.elapsed_hours,z.abs_rate]);y=z.sq.to_numpy();w=1/z.groupby('date').date.transform('size').to_numpy();return np.linalg.lstsq(X*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=None)[0],np.linalg.cond(X*np.sqrt(w[:,None]))
print('variance sample',len(d),d.date.nunique(),'max date',d.date.value_counts().iloc[0]);bet,cond=fit(d);print('variance OLS coefficients',bet,'condition number',cond)
a=d[['abs_deltaP_hPa','elapsed_hours','abs_rate']];print('predictor correlation\n',a.corr().to_string());rng=np.random.default_rng(20261204);dates=d.date.unique();groups={i:g for i,g in d.groupby('date')};boot=[]
for _ in range(1200):
 samples=rng.choice(dates,len(dates),replace=True);parts=[]
 for j,k in enumerate(samples):v=groups[k].copy();v['date']=j;parts.append(v)
 x=pd.concat(parts,ignore_index=True); boot.append(fit(x)[0])
boot=np.asarray(boot);out=pd.DataFrame({'term':['intercept','abs_deltaP_hPa','elapsed_hours','abs_rate_diff_hPa_h'],'coefficient_ms2':bet,'lower':np.quantile(boot,.025,axis=0),'upper':np.quantile(boot,.975,axis=0)});out.to_csv(r/'variance_exploration.csv',index=False);print(out.to_string(index=False));exclude=d[d.date!=20260206];print('without major date',len(exclude),exclude.date.nunique(),fit(exclude)[0]);d.to_csv(r/'variance_inputs.csv',index=False)
q=pd.read_csv(r/'inputs/roi_measured_vs_local_proxy.csv').sort_values('roi');x=q.theory_pixel_hPa.to_numpy();y=q.coefficient_pixel_per_hPa.to_numpy();X=np.column_stack([x,np.ones(6)]);co=np.linalg.lstsq(X,y,rcond=None)[0];print('ROI fixed-proxy OLS slope,intercept',co)
z=pd.read_csv(r/'inputs/per_date_pressure_statistics.csv');dates=sorted(z.date.unique());C=z.pivot(index='date',columns='roi',values='cov').loc[dates].to_numpy();V=z.pivot(index='date',columns='roi',values='var').loc[dates].to_numpy();ix=rng.integers(0,len(dates),(5000,len(dates)));yv=C[ix].sum(axis=1)/V[ix].sum(axis=1);cv=np.linalg.lstsq(X,yv.T,rcond=None)[0].T;print('ROI conditional bootstrap',np.quantile(cv,[.025,.975],axis=0));pd.DataFrame({'term':['slope','intercept'],'value':co,'ci025':np.quantile(cv,.025,axis=0),'ci975':np.quantile(cv,.975,axis=0)}).to_csv(r/'roi_proxy_fit_conditional.csv',index=False)
