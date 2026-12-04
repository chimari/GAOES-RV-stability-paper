#!/usr/bin/env python3
"""Audit aperture vs order labels recorded in IRAF ecidentify feature lists."""
import argparse
from pathlib import Path
import numpy as np,pandas as pd
parser=argparse.ArgumentParser();parser.add_argument('nights_directory',type=Path);args=parser.parse_args();rows=[]
for f in sorted(args.nights_directory.glob('*/database/ecpilot_ref.center')):
 date=f.parent.parent.name;found={a:set() for a in range(1,16)}
 for line in f.read_text().splitlines():
  s=line.split()
  if len(s)!=8:continue
  try:a=int(s[0]);o=int(s[1]);pix=float(s[2]);w=float(s[3]);
  except ValueError:continue
  if a in found and 0<pix<4200 and 5100<w<6000:found[a].add(o)
 for a,orders in found.items():
  for o in sorted(orders):rows.append({'date':date,'aperture':a,'physical_echelle_order_from_public_table':a+100,'iraf_ec_feature_order':o,'order_difference_iraf_minus_physical':o-(a+100)})
q=pd.DataFrame(rows);q.to_csv(Path(__file__).resolve().parent/'order_label_audit_by_date.csv',index=False);g=q.groupby(['aperture','physical_echelle_order_from_public_table','iraf_ec_feature_order','order_difference_iraf_minus_physical']).size().reset_index(name='n_date_databases');g.to_csv(Path(__file__).resolve().parent/'order_label_audit_summary.csv',index=False);print('files',q.date.nunique(),'records',len(q));print(g.to_string(index=False))
