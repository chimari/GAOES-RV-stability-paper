#!/usr/bin/env python3
"""Read-only FITS inventory: one provisional observing group per date directory."""
import argparse,csv,json,math,re,shutil,hashlib
from datetime import datetime,timedelta
from pathlib import Path
from astropy.io import fits
from qc_manifest import load_manifest,filter_comparisons
p=argparse.ArgumentParser();p.add_argument('--data-root',default='/home/taji/storage/GAOES-RV');p.add_argument('--output',required=True);p.add_argument('--end',default='2026-07-31');p.add_argument('--qc-2d',required=True,help='2D QA manifest CSV');args=p.parse_args()
end=datetime.strptime(args.end,'%Y-%m-%d').date()
if end>datetime(2026,8,8).date():raise SystemExit('Old calibration only valid through 2026-08-08; later dates require new reference')
root=Path(args.data_root).expanduser().resolve();out=Path(args.output).expanduser().resolve()
if not root.is_dir():raise SystemExit('Data root missing: '+str(root))
qc_map,qc_hash=load_manifest(Path(args.qc_2d).expanduser().resolve())
if out.exists():raise SystemExit('Output exists: '+str(out))
out.mkdir(parents=True);plans=out/'plans';plans.mkdir();table=[];qc_audit=[]
shutil.copyfile(Path(args.qc_2d).expanduser().resolve(),out/'qc_2d_manifest.csv')
if hashlib.sha256((out/'qc_2d_manifest.csv').read_bytes()).hexdigest()!=qc_hash:raise SystemExit('2D manifest changed while making inventory; do not use this inventory')
for folder in sorted(root.iterdir()):
 if not folder.is_dir() or not re.fullmatch(r'\d{8}',folder.name):continue
 try:date=datetime.strptime(folder.name,'%Y%m%d').date()
 except ValueError:continue
 if date<datetime(2023,8,1).date() or date>end:continue
 setting=20 if date<=datetime(2024,4,18).date() or date>=datetime(2025,1,10).date() else 19 if datetime(2024,4,26).date()<=date<=datetime(2024,8,6).date() else 21 if datetime(2024,8,7).date()<=date<=datetime(2024,12,21).date() else None
 anchors=[datetime.strptime(x,'%Y-%m-%d').date() for x in ('2024-04-26','2024-08-07','2025-01-10')];near=any(abs((date-x).days)<=3 for x in anchors)
 plan={'date':folder.name,'nominal_room_C':setting,'setting_source':'dx_and_user_accepted','near_transition_3d':near,'data_dir':str(folder),'comparison_ids':[],'flat_ids':[],'status':'blocked','reason':[],'notes':[],'header_errors':[]}
 data={};fs=sorted(folder.glob('GRA????????.fits'))
 for f in fs:
  try:
   h=fits.getheader(f,0);typ=str(h.get('DATA-TYP',h.get('DATA_TYP',''))).strip().upper()
   if typ not in ('FLAT','COMPARISON'):continue
   n=f.name[3:11];t=float(h.get('MJD',h.get('MJD-OBS',float('nan'))));ex=float(h.get('EXPTIME',float('nan')))
   def number(k):
    try:
     x=float(h.get(k));return x if math.isfinite(x) else None
    except (TypeError,ValueError):return None
   data[n]={'type':typ,'object':str(h.get('OBJECT','')).strip(),'mjd':t if math.isfinite(t) else None,'exptime':ex if math.isfinite(ex) else None,'pressure_start':number('OUT-PSTR'),'pressure_end':number('OUT-PEND'),'temperature_start':number('OUT-TSTR'),'temperature_end':number('OUT-TEND'),'binning':str(h.get('CCDSUM','')).strip(),'slit':str(h.get('SLIT','')).strip()}
  except Exception as e:plan['header_errors'].append({'file':f.name,'error':str(e)})
 comp=sorted([(n,v) for n,v in data.items() if v['type']=='COMPARISON' and v['mjd'] is not None],key=lambda x:(x[1]['mjd'],x[0]));badcomp=[n for n,v in data.items() if v['type']=='COMPARISON' and v['mjd'] is None]
 comp,decisions=filter_comparisons(folder.name,comp,qc_map)
 plan['qc_2d_manifest_sha256']=qc_hash;plan['qc_2d_decisions']=decisions
 for decision in decisions:qc_audit.append({'date':folder.name,**decision})
 if not comp:
  if decisions:
   plan['reason'].append('no COMPARISON accepted by 2D frame selection')
   if badcomp:plan['reason'].append('comparison missing MJD: '+','.join(badcomp))
   if plan['header_errors']:plan['reason'].append('one or more FITS headers unreadable; inspect header_errors')
   (plans/(folder.name+'.json')).write_text(json.dumps(plan,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
   table.append({'date':folder.name,'nominal_room_C':setting,'near_transition_3d':near,'status':'blocked','n_comparison':0,'n_flat':0,'flat_side':'','reason':'; '.join(plan['reason']),'notes':'all comparisons rejected or not in 2D selection'})
   continue
  if badcomp or plan['header_errors']:
   plan['reason'].append('no usable COMPARISON but missing MJD or unreadable header; manual review')
   (plans/(folder.name+'.json')).write_text(json.dumps(plan,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
   table.append({'date':folder.name,'nominal_room_C':setting,'near_transition_3d':near,'status':'blocked','n_comparison':0,'n_flat':0,'flat_side':'','reason':'; '.join(plan['reason']),'notes':'unreadable or invalid headers'})
  continue
 if setting is None:plan['reason'].append('temperature setting unresolved')
 if badcomp:plan['reason'].append('comparison missing MJD: '+','.join(badcomp))
 if any(not q['used'] for q in decisions):plan['notes'].append('2D frame selection omitted '+str(sum(not q['used'] for q in decisions))+' comparison(s); see qc_2d_decisions')
 ids=[x[0] for x in comp];plan['comparison_ids']=ids;plan['comparison_headers']={n:v for n,v in comp};ref=comp[0][1];refm=ref['mjd']
 for n,v in comp:
  ps,pe=v['pressure_start'],v['pressure_end'];ts,te=v['temperature_start'],v['temperature_end']
  v['pressure_mean']=(ps+pe)/2 if ps is not None and pe is not None else None
  v['temperature_mean']=(ts+te)/2 if ts is not None and te is not None else None
 if any(v['pressure_start'] is None or v['pressure_end'] is None or not (800 <= v['pressure_start'] <= 1100 and 800 <= v['pressure_end'] <= 1100) for n,v in comp):plan['reason'].append('one or more OUT-PSTR/OUT-PEND values missing or outside 800..1100 hPa')
 if any(v['temperature_start'] is None or v['temperature_end'] is None for n,v in comp):plan['notes'].append('one or more OUT-TSTR/OUT-TEND values missing; temperature mean unavailable')
 if any(v['exptime'] is None for n,v in comp):plan['reason'].append('one or more comparison frames missing EXPTIME')
 if len(comp)>1 and (comp[-1][1]['mjd']-refm)*24>18:plan['reason'].append('comparison group spans more than 18 h; split observing dates manually')
 if any(comp[i][1]['mjd']<=comp[i-1][1]['mjd'] for i in range(1,len(comp))):plan['reason'].append('comparison timestamps not strictly increasing')
 flat=sorted([(int(n),v) for n,v in data.items() if v['type']=='FLAT' and v['mjd'] is not None and v['exptime'] is not None]);groups=[]
 for n,v in flat:
  if groups and n==groups[-1][-1][0]+1 and abs(v['exptime']-groups[-1][-1][1]['exptime'])<1e-5 and 0 < v['mjd']-groups[-1][-1][1]['mjd'] < 600/86400:groups[-1].append((n,v))
  else:groups.append([(n,v)])
 choices=[]
 for g in groups:
  if len(g)<20:continue
  if g[-1][1]['mjd']<refm:sel=g[-20:];side='before';delta=(refm-sel[-1][1]['mjd'])*24
  elif g[0][1]['mjd']>refm:sel=g[:20];side='after';delta=(sel[0][1]['mjd']-refm)*24
  else:continue
  if delta<=2:choices.append((delta,side,sel))
 choices.sort(key=lambda z:z[0]);plan['flat_group_candidates']=[{'side':side,'distance_hr':delta,'first':f'{sel[0][0]:08d}','last':f'{sel[-1][0]:08d}'} for delta,side,sel in choices]
 if not choices:plan['reason'].append('no 20 consecutive FLATs on same date within 2 h before/after reference')
 else:
  if len(choices)>1 and abs(choices[1][0]-choices[0][0])<5/60:plan['reason'].append('two candidate flat groups within 5 min of equally near')
  delta,side,sel=choices[0]
  if side=='after' and len(comp)>1 and sel[-1][1]['mjd']>=comp[1][1]['mjd']:plan['reason'].append('later flat ends after next comparison; manual review required')
  plan['flat_ids']=[f'{n:08d}' for n,v in sel];plan['flat_selection']=side;plan['flat_distance_hours']=delta;plan['flat_headers']={f'{n:08d}':v for n,v in sel}
  for key in ('binning','slit'):
   vals={v[key] for n,v in sel+comp if v[key]}
   if len(vals)>1:plan['reason'].append(f'inconsistent {key}: {sorted(vals)}')
   if any(not v[key] for n,v in sel+comp):plan['notes'].append(f'{key} missing in some headers; verify instrument configuration')
 if plan['header_errors']:plan['reason'].append('one or more FITS headers unreadable; inspect header_errors')
 if len(ids)==1:plan['notes'].append('only one comparison; no within-group pairs')
 if near:plan['notes'].append('within 3 days of first observed setting change; settling unknown')
 if not plan['reason']:plan['status']='ready'
 (plans/(folder.name+'.json')).write_text(json.dumps(plan,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
 table.append({'date':folder.name,'nominal_room_C':setting,'near_transition_3d':near,'status':plan['status'],'n_comparison':len(ids),'n_flat':len(plan['flat_ids']),'flat_side':plan.get('flat_selection',''),'reason':'; '.join(plan['reason']),'notes':'; '.join(plan['notes'])})
 print(folder.name,plan['status'],'comparison',len(ids),'flat',plan.get('flat_selection','-'),flush=True)
with (out/'inventory.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(table[0]) if table else ['date','status']);w.writeheader();w.writerows(table)
with (out/'qc_2d_audit.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['date','frame_id','status_2d','mjd','used']);w.writeheader();w.writerows(qc_audit)
print('inventory finished:',out,'groups',len(table),'ready',sum(x['status']=='ready' for x in table),flush=True)
