from pathlib import Path
import json
import numpy as np,pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupKFold
R=Path(__file__).resolve().parent
p=pd.read_csv(R.parent/'data'/'GAOES_604_pairs.csv',dtype={'date':str,'frame':str,'reference_id':str}).sort_values(['date','target_mjd']).reset_index(drop=True)
assert len(p)==604 and p.date.nunique()==331 and (p.elapsed_hours>0).all() and not p.duplicated(['date','frame']).any()
p['prev_pressure']=p.groupby('date').pressure_mean_hPa.shift(1);p['prev_hours']=p.groupby('date').elapsed_hours.shift(1);p['prev_frame']=p.groupby('date').frame.shift(1)
p['earlier_target']=p.prev_pressure.notna();p['gap_h']=p.elapsed_hours-p.prev_hours;p['dp_previous_from_reference']=p.prev_pressure-p.reference_pressure_mean_hPa;p['dp_recent']=p.pressure_mean_hPa-p.prev_pressure
p['history_eligible']=p.earlier_target & p.gap_h.ge(1-1e-9)
assert (p.loc[p.earlier_target,'gap_h']>0).all()
p.to_csv(R/'frame_history.csv',index=False)
y=p.residual_ms.to_numpy(); dates=p.date.to_numpy(); n=len(p)
models={'pressure': ['delta_pressure_hPa'],'time':['elapsed_hours'],'pressure_time':['delta_pressure_hPa','elapsed_hours'],'pressure_time_outdoorT':['delta_pressure_hPa','elapsed_hours','dT_out_C']}
# Zero-intercept model preserves zero offset at the reference. Pair- and equal-night weighting.
def fit(X,y,w):
 sq=np.sqrt(w);return np.linalg.lstsq(X*sq[:,None],y*sq,rcond=None)[0]
def weights(day,mode):
 if mode=='pair':return np.ones(len(day))
 counts=pd.Series(day).map(pd.Series(day).value_counts()).to_numpy();return 1/counts
def metrics(values,ds):
 vals=np.asarray(values);d=pd.DataFrame({'date':ds,'sq':vals**2,'value':vals});return {'pair_rms':np.sqrt(np.mean(vals**2)), 'night_rms':np.sqrt(d.groupby('date').sq.mean().mean()),'pair_mean':np.mean(vals),'night_mean':d.groupby('date').value.mean().mean(),'n_pairs':len(d),'n_nights':d.date.nunique()}
rows=[]
for mode in ['pair','night']:
 w=weights(dates,mode)
 for name,cols in models.items():
  X=p[cols].to_numpy(); coef=fit(X,y,w)
  rng=np.random.default_rng(20261203);gs=[np.flatnonzero(dates==k) for k in np.unique(dates)];bs=[]
  for i in range(3000):
   ix=rng.integers(0,len(gs),len(gs));ind=np.concatenate([gs[j] for j in ix]);ww=w[ind];bs.append(fit(X[ind],y[ind],ww))
  lo,hi=np.quantile(bs,[.025,.975],axis=0)
  for col,c,l,h in zip(cols,coef,lo,hi):rows.append(dict(weight=mode,model=name,feature=col,coefficient=c,low95=l,high95=h,n=n,dates=len(gs)))
pd.DataFrame(rows).to_csv(R/'coefficients_night_bootstrap.csv',index=False)
# Common predictions across models/folds so comparisons are paired.
cv=[]
for typ in ['group5','forward']:
 if typ=='group5':splits=list(GroupKFold(n_splits=5).split(p,groups=p.date))
 else:
  days=np.array(sorted(p.date.unique()));chunks=np.array_split(days,6);splits=[]
  for k in range(1,6):
   train=np.isin(dates,np.concatenate(chunks[:k]));test=np.isin(dates,chunks[k]);splits.append((np.flatnonzero(train),np.flatnonzero(test)))
 for k,(tr,te) in enumerate(splits):
  for mode in ['pair','night']:
   cv.extend(dict(split=typ,fold=k,training_weight=mode,model='theory_only',index=int(i),prediction=0.,residual=float(y[i])) for i in te)
   for name,cols in models.items():
    X=p[cols].to_numpy();coef=fit(X[tr],y[tr],weights(dates[tr],mode));pred=X[te]@coef
    cv.extend(dict(split=typ,fold=k,training_weight=mode,model=name,index=int(i),prediction=float(v),residual=float(a-b)) for i,v,a,b in zip(te,pred,y[te],pred))
cv=pd.DataFrame(cv);cv.to_csv(R/'cv_pair_predictions.csv',index=False)
metrics_rows=[]
for (s,w,m),z in cv.groupby(['split','training_weight','model']):
 idx=z['index'].to_numpy();vals=z.residual.to_numpy();metrics_rows.append(dict(split=s,weight=w,model=m,**metrics(vals,dates[idx])))
pd.DataFrame(metrics_rows).to_csv(R/'cv_metrics.csv',index=False)
# Paired, night-level bootstrap on fixed forward-CV predictions (not retraining).
def cv_compare(split,model,weight,mode='pair'):
 q=cv[(cv.split==split)&(cv.training_weight==weight)];base=q[q.model=='theory_only'].set_index('index').residual;alt=q[q.model==model].set_index('index').residual;assert base.index.equals(alt.index);ind=base.index.to_numpy();df=pd.DataFrame({'date':dates[ind],'a':base.to_numpy()**2,'b':alt.to_numpy()**2}).groupby('date').agg({'a':['sum','count','mean'],'b':['sum','mean']});rng=np.random.default_rng(20261204);arr=df.to_numpy();nights=len(arr);draw=rng.integers(0,nights,(3000,nights));s=arr[draw]
 if mode=='pair':delta=np.sqrt(s[:,:,0].sum(axis=1)/s[:,:,1].sum(axis=1))-np.sqrt(s[:,:,3].sum(axis=1)/s[:,:,1].sum(axis=1))
 else:delta=np.sqrt(s[:,:,2].mean(axis=1))-np.sqrt(s[:,:,4].mean(axis=1))
 return np.quantile(delta,[.025,.5,.975])
ci=[]
for w in ['pair','night']:
 for name in models:
  for mode in ['pair','night']:
   z=cv_compare('forward',name,w,mode);ci.append({'split':'forward','training_weight':w,'model':name,'score_weight':mode,'low95':z[0],'median':z[1],'high95':z[2]})
pd.DataFrame(ci).to_csv(R/'forward_rms_difference_bootstrap.csv',index=False)
# Descriptive elapsed-time bins; no claims that bins match on pressure or season.
p['elapsed_bin']=pd.cut(p.elapsed_hours,[0,3,6,9,12,100],right=False,labels=['0–<3','3–<6','6–<9','9–<12','≥12'])
bins=[]
for label,g in p.groupby('elapsed_bin',observed=True):
 vals=g.residual_ms.to_numpy();z=metrics(vals,g.date.to_numpy());bins.append(dict(bin=str(label),**z,median_abs=np.median(np.abs(vals)),median_deltaP=g.delta_pressure_hPa.median(),median_deltaT=g.dT_out_C.median()))
pd.DataFrame(bins).to_csv(R/'elapsed_bins.csv',index=False)
# sparse history subset: regress residual on baseline dp, time and earlier pressure change
h=p[p.history_eligible].copy();h['time_previous']=h.prev_hours
h.to_csv(R/'sparse_history_subset.csv',index=False);hist=[]
for mode in ['pair','night']:
 X=h[['delta_pressure_hPa','elapsed_hours','dp_previous_from_reference']].to_numpy();yy=h.residual_ms.to_numpy();dd=h.date.to_numpy();w=weights(dd,mode);coef=fit(X,yy,w)
 rng=np.random.default_rng(20261205);groups=[np.flatnonzero(dd==k) for k in np.unique(dd)];b=[]
 for j in range(3000):
  ix=rng.integers(0,len(groups),len(groups));ind=np.concatenate([groups[t] for t in ix]);ww=w[ind];b.append(fit(X[ind],yy[ind],ww))
 lo,hi=np.quantile(b,[.025,.975],axis=0)
 for feature,v,l,u in zip(['delta_pressure_hPa','elapsed_hours','dp_previous_from_reference'],coef,lo,hi):hist.append({'weight':mode,'feature':feature,'coef':v,'low95':l,'high95':u,'n_pairs':len(h),'n_nights':h.date.nunique()})
pd.DataFrame(hist).to_csv(R/'sparse_history_coefficients.csv',index=False)
# 76-pair night sensitivity, all-data no-intercept
sens=[]
for label,q in [('all',p),('without_20260206',p[p.date!='20260206']),('without_three_large_nights',p[~p.date.isin(['20230802','20231121','20260228'])])]:
 for mode in ['pair','night']:
  dd=q.date.to_numpy();coef=fit(q[['delta_pressure_hPa','elapsed_hours','dT_out_C']].to_numpy(),q.residual_ms.to_numpy(),weights(dd,mode));sens.append(dict(sample=label,weight=mode,dp=coef[0],time=coef[1],dT=coef[2],**metrics(q.residual_ms,dd)))
pd.DataFrame(sens).to_csv(R/'sensitivity.csv',index=False)
print('bins\n',pd.DataFrame(bins).to_string(index=False));print('coefficients\n',pd.DataFrame(rows).to_string(index=False));print('CV\n',pd.DataFrame(metrics_rows).to_string(index=False));print('forward bootstrap\n',pd.DataFrame(ci).to_string(index=False));print('history\n',pd.DataFrame(hist).to_string(index=False));print('sensitivity\n',pd.DataFrame(sens).to_string(index=False))
