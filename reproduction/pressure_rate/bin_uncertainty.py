from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parent;p=pd.read_csv(R/'pairs_pressure_rate.csv',dtype={'date':str});ds=p.date.to_numpy();dp=p.delta_pressure_hPa.to_numpy();y=p.residual_ms.to_numpy();raw=p.uncorrected_median_ms.to_numpy();f=p.cv_fold.to_numpy();cv=np.empty(len(p))
for k in np.unique(f):
 tr=f!=k;te=~tr;beta=np.dot(dp[tr],raw[tr])/np.dot(dp[tr],dp[tr]);cv[te]=raw[te]-beta*dp[te]
intervals=[(0,.5),(.5,1),(1,2),(2,4),(4,np.inf)];dates=np.unique(ds);gs=[np.flatnonzero(ds==d) for d in dates];rng=np.random.default_rng(20261205);vals=[[] for _ in intervals];diff=[]
def estimates(ix,lo,hi):
 z=ix[(np.abs(dp[ix])>=lo)&(np.abs(dp[ix])<hi)];
 if not len(z):return (np.nan,np.nan)
 return np.sqrt(np.mean(y[z]**2)),np.sqrt(np.mean(cv[z]**2))
for _ in range(3000):
 ix=np.concatenate([gs[k] for k in rng.integers(0,len(gs),len(gs))]);rr=[estimates(ix,lo,hi) for lo,hi in intervals]
 for j,(v,e) in enumerate(rr):vals[j].append((v,e))
 diff.append(rr[-1][0]-rr[0][0])
out=[]
for i,(lo,hi) in enumerate(intervals):
 ind=np.flatnonzero((abs(dp)>=lo)&(abs(dp)<hi));v,e=estimates(ind,lo,hi);q=np.nanquantile(np.array(vals[i]),[.025,.975],axis=0);out.append(dict(abs_dp_lower=lo,abs_dp_upper=hi,pairs=len(ind),dates=len(np.unique(ds[ind])),theory_rms=v,theory_low=q[0,0],theory_high=q[1,0],empirical_groupcv_rms=e,empirical_low=q[0,1],empirical_high=q[1,1]))
pd.DataFrame(out).to_csv(R/'pressure_bins_bootstrap.csv',index=False);print(pd.DataFrame(out).to_string(index=False));print('high-low difference (fixed bins), 95%',np.nanquantile(diff,[.025,.5,.975]))
