#!/usr/bin/env python3
"""Recompute each line and frame-median predictions using RH 50% and 0%."""
import argparse
from pathlib import Path
import numpy as np,pandas as pd
from theory import refractive_index_dry,measured_velocity,humid_velocity
R=Path(__file__).resolve().parent
arg=argparse.ArgumentParser();arg.add_argument('nights_dir',type=Path);args=arg.parse_args()
p=pd.read_csv(R/'pairs_and_cross_validation.csv',dtype={'date':str,'frame':str});p.frame=p.frame.str.zfill(8);assert not p.duplicated(['date','frame']).any();parts=[];frame_parts=[];maxerr=0.
for date,g in p.groupby('date'):
 z=pd.read_csv(args.nights_dir/date/'line_comparison.csv',dtype={'frame':str});z.frame=z.frame.str.zfill(8);z=z.merge(g[['frame','pressure_mean_hPa','reference_pressure_mean_hPa','nominal_room_C']],on='frame',how='inner',validate='many_to_one')
 wave=z.lab_A.to_numpy();vac=wave*refractive_index_dry(wave,1013.25,15);t=z.nominal_room_C.to_numpy();p0=z.reference_pressure_mean_hPa.to_numpy();p1=z.pressure_mean_hPa.to_numpy()
 dry=measured_velocity(vac,p0,p1,t);wet=humid_velocity(vac,p0,p1,t,.5,.5)
 maxerr=max(maxerr,float(np.nanmax(np.abs(dry-z.theory_predicted_ms.to_numpy()))))
 z['humid50_theory_ms']=wet
 z['humid50_residual_ms']=z.uncorrected_ms.to_numpy()-wet
 fsum=z.groupby('frame',as_index=False).agg(humid50_theory_median_ms=('humid50_theory_ms','median'),humid50_residual_median_ms=('humid50_residual_ms','median'),dry_residual_median_ms=('theory_corrected_ms','median'));fsum['date']=date;frame_parts.append(fsum)
 v=z.groupby(['frame','aperture'],as_index=False).agg(humid50_theory_median_ms=('humid50_theory_ms','median'),dry_check_median_ms=('theory_predicted_ms','median'),humid_n_lines=('lab_A','size'));v['date']=date;parts.append(v)
frames=pd.concat(frame_parts,ignore_index=True);assert len(frames)==606;frames.to_csv(R/'frame_humidity50_results.csv',index=False)
a=pd.concat(parts,ignore_index=True);assert len(a)==9090;a.to_csv(R/'aperture_frame_humidity50_theory.csv',index=False);print('groups',len(a),'maximum dry line error m/s',maxerr)
