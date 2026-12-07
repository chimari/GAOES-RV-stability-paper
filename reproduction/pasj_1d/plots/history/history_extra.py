from pathlib import Path
import numpy as np,pandas as pd
from sklearn.model_selection import GroupKFold
R=Path(__file__).resolve().parent
h=pd.read_csv(R/'sparse_history_subset.csv',dtype={'date':str,'frame':str,'reference_id':str,'prev_frame':str});p=pd.read_csv(R/'frame_history.csv',dtype={'date':str,'frame':str,'reference_id':str})
lookup=p.set_index(['date','frame']);h['previous_residual_ms']=[lookup.loc[(r.date,r.prev_frame),'residual_ms'] for r in h.itertuples()];h['increment_residual_ms']=h.residual_ms-h.previous_residual_ms
h['recent_temp_change_C']=[lookup.loc[(r.date,r.frame),'temperature_mean_C']-lookup.loc[(r.date,r.prev_frame),'temperature_mean_C'] for r in h.itertuples()]
h.to_csv(R/'successive_pair_increments.csv',index=False)
def weight(d,mode):return np.ones(len(d)) if mode=='pair' else 1/pd.Series(d).map(pd.Series(d).value_counts()).to_numpy()
def fit(X,y,w):
 sw=np.sqrt(w);return np.linalg.lstsq(X*sw[:,None],y*sw,rcond=None)[0]
results=[]
for mode in ['pair','night']:
 dd=h.date.to_numpy();w=weight(dd,mode);ys=h.increment_residual_ms.to_numpy()
 for name,cols in [('pressure_and_time',['dp_recent','gap_h']),('pressure_time_outdoorT',['dp_recent','gap_h','recent_temp_change_C'])]:
  X=h[cols].to_numpy();coef=fit(X,ys,w);rng=np.random.default_rng(20261208);groups=[np.flatnonzero(dd==k) for k in np.unique(dd)];b=[]
  for j in range(3000):
   ix=rng.integers(0,len(groups),len(groups));ind=np.concatenate([groups[t] for t in ix]);b.append(fit(X[ind],ys[ind],w[ind]))
  lo,hi=np.quantile(b,[.025,.975],axis=0)
  for col,v,l,u in zip(cols,coef,lo,hi):results.append({'weight':mode,'model':name,'feature':col,'coef':v,'low95':l,'high95':u,'n_pairs':len(h),'n_nights':h.date.nunique()})
pd.DataFrame(results).to_csv(R/'successive_pair_coefficients.csv',index=False)
# Fixed sparse-history subset; previous sampling gap >=1h. First 1/6th of nights train-only in forward test.
rows=[];dd=h.date.to_numpy();yy=h.residual_ms.to_numpy();models={'theory_only':[],'pressure_time':['delta_pressure_hPa','elapsed_hours'],'pressure_time_previousP':['delta_pressure_hPa','elapsed_hours','dp_previous_from_reference']}
for split in ['group5','forward']:
 if split=='group5':folds=list(GroupKFold(5).split(h,groups=dd))
 else:
  chunks=np.array_split(np.array(sorted(set(dd))),6);folds=[(np.flatnonzero(np.isin(dd,np.concatenate(chunks[:k]))),np.flatnonzero(np.isin(dd,chunks[k]))) for k in range(1,6)]
 for k,(tr,te) in enumerate(folds):
  for mode in ['pair','night']:
   for name,cols in models.items():
    pred=np.zeros(len(te)) if not cols else h[cols].to_numpy()[te]@fit(h[cols].to_numpy()[tr],yy[tr],weight(dd[tr],mode))
    rows.extend({'split':split,'fold':k,'weight':mode,'model':name,'index':int(i),'residual':float(r)} for i,r in zip(te,yy[te]-pred))
c=pd.DataFrame(rows);c.to_csv(R/'history_cv_predictions.csv',index=False);out=[]
for (split,mode,name),g in c.groupby(['split','weight','model']):
 e=g.residual.to_numpy();d=dd[g['index'].to_numpy()];z=pd.DataFrame({'d':d,'sq':e**2});out.append({'split':split,'weight':mode,'model':name,'pairs':len(e),'nights':z.d.nunique(),'pair_rms':np.sqrt(np.mean(e**2)),'night_rms':np.sqrt(z.groupby('d').sq.mean().mean())})
pd.DataFrame(out).to_csv(R/'history_cv_metrics.csv',index=False)
# Additional effect of elapsed time beyond pressure on fixed forward predictions.
c=pd.read_csv(R/'cv_pair_predictions.csv');allp=pd.read_csv(R.parent/'data'/'GAOES_604_pairs.csv',dtype={'date':str}).sort_values(['date','target_mjd']).reset_index(drop=True);out2=[]
for mode in ['pair','night']:
 z=c[(c.split=='forward')&(c.training_weight==mode)];a=z[z.model=='pressure'].set_index('index').residual;b=z[z.model=='pressure_time'].set_index('index').residual;assert a.index.equals(b.index);ind=a.index.to_numpy();g=pd.DataFrame({'date':allp.iloc[ind].date.to_numpy(),'a':a.to_numpy()**2,'b':b.to_numpy()**2}).groupby('date').agg({'a':['sum','count','mean'],'b':['sum','mean']}).to_numpy();rng=np.random.default_rng(20261206);draw=g[rng.integers(0,len(g),(5000,len(g)))];
 for scoring in ['pair','night']:
  v=np.sqrt(draw[:,:,0].sum(axis=1)/draw[:,:,1].sum(axis=1))-np.sqrt(draw[:,:,3].sum(axis=1)/draw[:,:,1].sum(axis=1)) if scoring=='pair' else np.sqrt(draw[:,:,2].mean(axis=1))-np.sqrt(draw[:,:,4].mean(axis=1));lo,med,hi=np.quantile(v,[.025,.5,.975]);out2.append({'training_weight':mode,'score_weight':scoring,'low95':lo,'median':med,'high95':hi})
pd.DataFrame(out2).to_csv(R/'time_added_vs_pressure_bootstrap.csv',index=False)
print('Increments\n',pd.DataFrame(results).to_string(index=False));print('history CV\n',pd.DataFrame(out).to_string(index=False));print('extra time\n',pd.DataFrame(out2).to_string(index=False))
