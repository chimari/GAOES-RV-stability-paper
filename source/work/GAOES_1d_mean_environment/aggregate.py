#!/usr/bin/env python3
"""Inspect completed archives and compare dry-air theory with held-out-night linear coefficient."""
import argparse,io,json,tarfile
from pathlib import Path
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--include-flagged',action='store_true');a=p.parse_args();root=Path(a.output).expanduser().resolve();state=json.loads((root/'status.json').read_text());rows=[];focus_rows=[];versions=[];exclusions=[]
for date,st in sorted(state.items()):
 if st.get('status')!='completed':continue
 f=Path(st['archive']);qa=st.get('qa',{});reasons=[]
 if qa.get('aperture_check')!=0 or qa.get('aperture_grid')!=0:reasons.append('aperture QA failed')
 if qa.get('too_few_matched_lines',0)>0:reasons.append('some target(s) have too few lines')
 if qa.get('middle_offset_abs_over_4px',0)>0:reasons.append('central peak beyond 4 px; inspect')
 if qa.get('non_five_peaks',0)>2:reasons.append('more than 2 sampled sections have !=5 detected peaks')
 if 'not parsed' in qa.get('baseline_fit_log','not parsed'):reasons.append('baseline fit line not parsed')
 if qa.get('baseline_reference',0)>0 and qa.get('baseline_found',0)/qa['baseline_reference']<0.70:reasons.append('baseline found fraction < 0.70, provisional QA threshold')
 if qa.get('baseline_rms_A') is None or qa.get('baseline_rms_A',0)>0.01:reasons.append('baseline RMS unavailable or > 0.01 A, provisional QA threshold')
 try:
  with tarfile.open(f,'r:gz') as t:
   pl=json.load(t.extractfile('input_plan.json'));df=pd.read_csv(t.extractfile('night_summary.csv'),dtype={'date':str,'frame':str})
   try:version=json.load(t.extractfile('pipeline_version.json'))
   except (KeyError,TypeError):version={} 
   versions.append({'date':date,'pipeline_sha256':version.get('pipeline_sha256'),'focus_catalog_sha256':version.get('focus_catalog_sha256')})
   try: focus=pd.read_csv(t.extractfile('focus_lines.csv'),dtype={'date':str,'frame':str})
   except (KeyError,TypeError):focus=None
  if pl.get('near_transition_3d'):reasons.append('near nominal temperature transition')
  if reasons and not a.include_flagged:exclusions.append({'date':date,'reason':'; '.join(reasons)});continue
  if 'status' not in df.columns:df['status']='ok'
  df['review_flags']='; '.join(reasons);df['flat_selection']=pl.get('flat_selection','unknown');rows.append(df)
  if focus is not None:
   focus['review_flags']='; '.join(reasons);focus['flat_selection']=pl.get('flat_selection','unknown');focus_rows.append(focus)
 except Exception as e:exclusions.append({'date':date,'reason':'archive read error: '+repr(e)})
output=root/'aggregate';output.mkdir(exist_ok=True);pd.DataFrame(versions).to_csv(output/'versions.csv',index=False)
if len({str(x['focus_catalog_sha256']) for x in versions})>1:print('WARNING: multiple focus catalogs in archives; inspect versions.csv before comparing widths')
if len({str(x['pipeline_sha256']) for x in versions})>1:print('WARNING: multiple pipeline versions in archives; inspect versions.csv before comparing')
pd.DataFrame(exclusions,columns=['date','reason']).to_csv(output/'excluded.csv',index=False)
if not rows:raise SystemExit('No eligible completed groups. Inspect aggregate/excluded.csv; optionally --include-flagged')
if focus_rows:pd.concat(focus_rows,ignore_index=True).to_csv(output/'focus_lines_all.csv',index=False)
d=pd.concat(rows,ignore_index=True);d.to_csv(output/'frame_summary.csv',index=False);d=d[(d.status=='ok') & (d.delta_pressure_hPa.abs()>0.05)].copy()
if d.empty:raise SystemExit('No nonzero pressure pairs to fit')
# Each observing date receives equal total weight, not each exposure.
counts=d.groupby('date').frame.transform('size');d['weight']=1/counts
x=d.delta_pressure_hPa.to_numpy();y=d.uncorrected_median_ms.to_numpy();w=d.weight.to_numpy();dates=d.date.astype(str).to_numpy();den=(w*x*x).sum();slope=float((w*x*y).sum()/den)
d['empirical_full_fit_ms']=slope*d.delta_pressure_hPa;d['empirical_full_residual_ms']=d.uncorrected_median_ms-d.empirical_full_fit_ms
cv=np.full(len(d),np.nan)
for date in set(dates):
 tr=dates!=date;te=~tr;z=(w[tr]*x[tr]**2).sum()
 if z>1e-12:cv[te]=y[te]-(w[tr]*x[tr]*y[tr]).sum()/z*x[te]
d['empirical_cv_residual_ms']=cv;d.to_csv(output/'comparison.csv',index=False)
def wrms(v):
 a=np.asarray(v,float);m=np.isfinite(a);return float(np.sqrt(np.sum(w[m]*a[m]**2)/np.sum(w[m]))) if m.any() else None
by_temperature=[]
for temp,g in d.groupby('nominal_room_C'):
 xx=g.delta_pressure_hPa.to_numpy();yy=g.uncorrected_median_ms.to_numpy();ww=g.weight.to_numpy();groups=g.date.astype(str).to_numpy();denom=(ww*xx*xx).sum()
 if denom<=1e-12:continue
 estimate=float((ww*xx*yy).sum()/denom);err=np.full(len(g),np.nan)
 for date in set(groups):
  tr=groups!=date;te=~tr;q=(ww[tr]*xx[tr]**2).sum()
  if q>1e-12:err[te]=yy[te]-(ww[tr]*xx[tr]*yy[tr]).sum()/q*xx[te]
 def local_rms(v):
  z=np.asarray(v,float);m=np.isfinite(z);return float(np.sqrt(np.sum(ww[m]*z[m]**2)/np.sum(ww[m]))) if m.any() else None
 by_temperature.append({'temperature_C':float(temp),'n_dates':len(set(groups)),'n_pairs':len(g),'slope_ms_per_hPa':estimate,'rms_uncorrected_ms':local_rms(yy),'rms_theory_ms':local_rms(g.theory_corrected_median_ms),'rms_empirical_leave_one_date_out_ms':local_rms(err)})
pd.DataFrame(by_temperature).to_csv(output/'by_temperature.csv',index=False)
summary={'n_dates':len(set(dates)),'n_pairs':len(d),'slope_m_s_per_hPa':slope,'weight':'equal total weight per date','rms_uncorrected_ms':wrms(y),'rms_theory_ms':wrms(d.theory_corrected_median_ms),'rms_empirical_leave_one_date_out_ms':wrms(cv),'by_temperature':by_temperature,'include_flagged':a.include_flagged,'validation_unit':'date directory, not guaranteed unique observing night','caution':'Fit is provisional; measurement and instrument QA, time dependence and target science validation required.'}
(output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('Outputs:',output)
