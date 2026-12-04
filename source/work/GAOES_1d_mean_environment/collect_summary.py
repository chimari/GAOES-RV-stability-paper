#!/usr/bin/env python3
"""Create compact review package from completed per-date archives, without raw images."""
import argparse,io,json,tarfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--inventory',required=True);p.add_argument('--output',required=True);p.add_argument('--archive',required=True);a=p.parse_args()
inv=Path(a.inventory).expanduser().resolve();root=Path(a.output).expanduser().resolve();out=Path(a.archive).expanduser().resolve()
if not (root/'status.json').is_file() or not (inv/'inventory.csv').is_file():raise SystemExit('Missing status or inventory')
if out.exists():raise SystemExit('Output already exists')
state=json.loads((root/'status.json').read_text());chosen=['input_plan.json','night_summary.csv','line_comparison.csv','focus_catalog.csv','focus_lines.csv','focus_summary.csv','aperture_grid.csv','aperture_profiles.csv','pipeline_QA.json','pipeline_version.json','pilot_ecreidentify.log','database/apApNight','database/apAp.GAOES-RV.f8','database/ecpilot_ref.center']
with tarfile.open(out,'w:gz') as result:
 result.add(inv/'inventory.csv',arcname='inventory.csv');result.add(root/'status.json',arcname='status.json')
 for name in ('qc_2d_manifest.csv','qc_2d_audit.csv'):
  if (inv/name).is_file():result.add(inv/name,arcname=name)
 for plan in sorted((inv/'plans').glob('*.json')):result.add(plan,arcname='plans/'+plan.name)
 for p in sorted((root/'aggregate').glob('*')) if (root/'aggregate').exists() else []:
  if p.is_file():result.add(p,arcname='aggregate/'+p.name)
 for date,st in sorted(state.items()):
  if st.get('status')=='completed':
   with tarfile.open(st['archive'],'r:gz') as t:
    for name in chosen:
     try:inf=t.getmember(name);f=t.extractfile(inf)
     except KeyError:continue
     if f is not None:
      payload=f.read();info=tarfile.TarInfo(f'nights/{date}/{name}');info.size=len(payload);result.addfile(info,io.BytesIO(payload))
  elif st.get('logs'):
   for f in Path(st['logs']).glob('*.log'):
    if f.is_file():result.add(f,arcname=f'failed/{date}/{f.name}')
print('Created',out,'size',out.stat().st_size)
