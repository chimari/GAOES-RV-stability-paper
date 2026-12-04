from pathlib import Path
import numpy as np,pandas as pd
from sklearn.model_selection import GroupKFold
R=Path(__file__).resolve().parent;p=pd.read_csv(R/'pairs_pressure_rate.csv',dtype={'date':str})
def run(q,rate_name,label):
 q=q.dropna(subset=[rate_name]).copy();ds=q.date.to_numpy();y=q.residual_ms.to_numpy();x=q[['delta_pressure_hPa',rate_name]].to_numpy();X=np.column_stack([np.ones(len(q)),x]);X0=X[:,:2]
 counts=pd.Series(ds).value_counts();w=1/pd.Series(ds).map(counts).to_numpy();sw=np.sqrt(w);c=np.linalg.lstsq(X*sw[:,None],y*sw,rcond=None)[0];a=np.full(len(q),np.nan);b=a.copy()
 for tr,te in GroupKFold(5).split(X,groups=ds):
  wtr=1/pd.Series(ds[tr]).map(pd.Series(ds[tr]).value_counts()).to_numpy();sw=np.sqrt(wtr)
  for out,mat in [(a,X0),(b,X)]:out[te]=y[te]-mat[te]@np.linalg.lstsq(mat[tr]*sw[:,None],y[tr]*sw,rcond=None)[0]
 def rms_date(res):return np.sqrt(pd.DataFrame({'date':ds,'sq':res**2}).groupby('date').sq.mean().mean())
 return dict(sample=label,pairs=len(q),dates=q.date.nunique(),rate_coefficient=c[2],rms_pressure_only=rms_date(a),rms_pressure_plus_rate=rms_date(b))
valid=p.dropna(subset=['rate_difference_60m_hPa_hr','rate_difference_30m_hPa_hr'])
rows=[run(p,'rate_difference_60m_hPa_hr','60min all eligible'),run(p[p.date!='20260206'],'rate_difference_60m_hPa_hr','60min without 2026-02-06'),run(valid,'rate_difference_60m_hPa_hr','60min common sample'),run(valid,'rate_difference_30m_hPa_hr','30min common sample')]
x=pd.DataFrame(rows);x.to_csv(R/'rate_sensitivity.csv',index=False);print(x.to_string(index=False))
