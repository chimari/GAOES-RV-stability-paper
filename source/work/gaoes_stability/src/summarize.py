#!/usr/bin/env python3
import argparse, json, os, sys
from pathlib import Path
import numpy as np
import pandas as pd
from fit_original import choose_best_delay

p=argparse.ArgumentParser()
p.add_argument('--outdir',required=True)
p.add_argument('--reference',required=True)
a=p.parse_args(); root=Path(a.outdir); ref=Path(a.reference); out=root/'analysis'; out.mkdir(parents=True,exist_ok=True)
rows=[]; comparisons=[]
for roi in range(6):
 name=f'ROI{roi}'; file=f'{name}_centroid_dxdy_log.csv'
 d=pd.read_csv(root/'measure'/name/file); old=pd.read_csv(ref/name/file)
 valid=d.flag.isin(['first','ok']); x=d[valid]
 row={'roi':name,'total':len(d),'ok_first':int(valid.sum()),'reject':int((d.flag=='reject').sum()),'mjd_min':float(d.mjd.min()),'mjd_max':float(d.mjd.max()),'dx_min':float(x.dx_abs.min()),'dx_max':float(x.dx_abs.max()),'dy_min':float(x.dy_abs.min()),'dy_max':float(x.dy_abs.max())}
 rows.append(row)
 for frame in (d,old): frame['file_key']=frame.path.map(lambda v:os.path.basename(str(v)))
 if d.file_key.duplicated().any() or old.file_key.duplicated().any(): raise SystemExit(f'duplicate FITS filenames in {name}: cannot safely compare')
 merged=old.merge(d,on='file_key',suffixes=('_ref','_new'),how='outer',indicator=True)
 matched=merged[merged._merge=='both'].copy(); matched['delta_mjd']=matched.mjd_new-matched.mjd_ref
 for c in ['dx_abs','dy_abs']:
  matched['delta_'+c]=matched[c+'_new']-matched[c+'_ref']
 matched.to_csv(out/f'{name}_baseline_matched.csv',index=False)
 entry={'roi':name,'reference_rows':len(old),'new_rows':len(d),'shared_files':len(matched),'reference_only':int((merged._merge=='left_only').sum()),'new_only':int((merged._merge=='right_only').sum()),'flag_disagreements':int((matched.flag_new!=matched.flag_ref).sum())}
 for c in ['delta_mjd','delta_dx_abs','delta_dy_abs']:
  entry['max_abs_'+c]=float(matched[c].abs().max()) if len(matched) else None
 comparisons.append(entry)
roi=pd.read_csv(root/'measure'/'ROI3'/'ROI3_centroid_dxdy_log.csv')
fits={}
for label,df in [('original_all_rows',roi),('accepted_only',roi[roi.flag.isin(['ok','first'])])]:
 result,scan=choose_best_delay(df,delay_min=0,delay_max=60,delay_step=1,smooth_days=15)
 fits[label]=result
 scan.to_csv(out/f'ROI3_delay_scan_{label}.csv',index=False)
pd.DataFrame(rows).to_csv(out/'roi_summary.csv',index=False)
pd.DataFrame(comparisons).to_csv(out/'baseline_comparison.csv',index=False)
with open(out/'model_summary.json','w') as f:json.dump(fits,f,indent=2,allow_nan=False)
print(pd.DataFrame(comparisons).to_string(index=False));print(json.dumps(fits,indent=2));print('Saved:',out)
