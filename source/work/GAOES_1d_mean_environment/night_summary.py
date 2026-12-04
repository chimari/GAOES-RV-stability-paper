#!/usr/bin/env python3
import sys,json
from pathlib import Path
import pandas as pd,numpy as np
from theory import refractive_index_dry,measured_velocity
if len(sys.argv)!=2:raise SystemExit('Usage: python night_summary.py WORKSPACE')
p=Path(sys.argv[1]).resolve();plan=json.loads((p/'input_plan.json').read_text());d=pd.read_csv(p/'lines_raw.csv');ids=plan['comparison_ids'];expected=['G'+x+'o_ecfw.fits' for x in ids];q=d[d.file.isin(expected)].pivot_table(index=['aperture','lab_A'],columns='file',values='v_ms');
if not set(expected).issubset(q.columns):raise SystemExit('Missing one or more extracted spectra in line table')
pres={i:float(plan['comparison_headers'][i]['pressure_mean']) for i in ids};rows=[];lines=[]
for i,f in zip(ids,expected):
 sub=q[[expected[0]]].dropna() if f==expected[0] else q[[expected[0],f]].dropna()
 h=plan['comparison_headers'][i];href=plan['comparison_headers'][ids[0]]
 env={'pressure_start':h['pressure_start'],'pressure_end':h['pressure_end'],'pressure_mean_hPa':pres[i],'reference_pressure_mean_hPa':pres[ids[0]],'temperature_start':h['temperature_start'],'temperature_end':h['temperature_end'],'temperature_mean_C':h['temperature_mean'],'reference_temperature_mean_C':href['temperature_mean']}
 if len(sub)<20:
  rows.append({'date':plan['date'],'nominal_room_C':plan['nominal_room_C'],'frame':i,**env,'delta_pressure_hPa':pres[i]-pres[ids[0]],'n':len(sub),'status':'too_few_matched_lines'});continue
 air=sub.index.get_level_values('lab_A').to_numpy();vac=air*refractive_index_dry(air,1013.25,15);v=np.zeros(len(sub)) if f==expected[0] else (sub[f]-sub[expected[0]]).to_numpy();pred=measured_velocity(vac,pres[ids[0]],pres[i],plan['nominal_room_C']);res=v-pred;dp=pres[i]-pres[ids[0]]
 rows.append({'date':plan['date'],'nominal_room_C':plan['nominal_room_C'],'frame':i,**env,'delta_pressure_hPa':dp,'n':len(sub),'status':'ok','uncorrected_median_ms':float(np.median(v)),'theory_predicted_median_ms':float(np.median(pred)),'theory_corrected_median_ms':float(np.median(res)),'theory_corrected_robust_scatter_ms':float(1.4826*np.median(np.abs(res-np.median(res))))})
 for (ap,w),o,t,r in zip(sub.index,v,pred,res):lines.append({'frame':i,'aperture':ap,'lab_A':w,'delta_pressure_hPa':dp,'uncorrected_ms':o,'theory_predicted_ms':t,'theory_corrected_ms':r})
pd.DataFrame(rows).to_csv(p/'night_summary.csv',index=False);pd.DataFrame(lines,columns=['frame','aperture','lab_A','delta_pressure_hPa','uncorrected_ms','theory_predicted_ms','theory_corrected_ms']).to_csv(p/'line_comparison.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
