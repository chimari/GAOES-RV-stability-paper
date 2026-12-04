#!/usr/bin/env python3
"""Focus proxies from the same rebinned spectra and Gaussian fits as night_lines.py."""
import sys,json,re
from pathlib import Path
import numpy as np,pandas as pd
from astropy.io import fits
if len(sys.argv)!=2:raise SystemExit('Usage: python focus_lines.py WORKSPACE')
w=Path(sys.argv[1]).resolve();here=Path(__file__).resolve().parent
plan=json.loads((w/'input_plan.json').read_text());catalog=pd.read_csv(here/'focus_catalog.csv');lines=pd.read_csv(w/'lines_raw.csv');lines['key']=lines.lab_A.round(5);catalog['key']=catalog.lab_A.round(5);results=[]
for ident in plan['comparison_ids']:
 name='G'+ident+'o_ecfw.fits';h=fits.getheader(w/name,0);keys=sorted(k for k in h if re.fullmatch(r'WAT2_\d{3}',k));wat=''.join(str(h[k]).ljust(68) for k in keys);steps={};beams={}
 for ap,desc in re.findall(r'spec(\d+)\s*=\s*"([^"]+)"',wat):
  a=desc.split()
  if int(a[2])!=0:raise RuntimeError('Nonlinear multispec axis unsupported')
  steps[int(ap)]=abs(float(a[4]));beams[int(ap)]=int(a[1])
 one=lines[lines.file==name].copy();one=one[['aperture','key','amp','sigma_pix','noise','observed_A']]
 if one.duplicated(['aperture','key']).any():raise RuntimeError('Duplicate line IDs in '+name)
 q=catalog.merge(one,on=['aperture','key'],how='left',validate='one_to_one');q['date']=plan['date'];q['frame']=ident;q['mjd']=plan['comparison_headers'][ident]['mjd'];q['p_end_hPa']=plan['comparison_headers'][ident]['pressure_end'];q['p_start_hPa']=plan['comparison_headers'][ident]['pressure_start'];q['p_mean_hPa']=plan['comparison_headers'][ident]['pressure_mean'];q['t_start_C']=plan['comparison_headers'][ident]['temperature_start'];q['t_end_C']=plan['comparison_headers'][ident]['temperature_end'];q['t_mean_C']=plan['comparison_headers'][ident]['temperature_mean'];q['nominal_room_C']=plan['nominal_room_C'];q['exptime_s']=h.get('EXPTIME',np.nan);q['iraf_beam_label']=q.aperture.map(beams);q['grid_step_A_per_pixel']=q.aperture.map(steps);q['fwhm_rebinned_pixel']=2*np.sqrt(2*np.log(2))*q.sigma_pix;q['fwhm_A']=q.fwhm_rebinned_pixel*q.grid_step_A_per_pixel;q['fwhm_kms']=299792.458*q.fwhm_A/q.lab_A;q['R_gaussian_proxy']=q.lab_A/q.fwhm_A;q['peak_per_s']=q.amp/q.exptime_s;q['amplitude_to_residual_scale']=q.amp/q.noise.replace(0,np.nan);q['measurement_status']=np.where(q.sigma_pix.notna(),'measured','not_detected_or_failed_quality_selection');q['raw_saturation_checked']=False;results.append(q)
out=pd.concat(results,ignore_index=True).drop(columns=['key']);out.to_csv(w/'focus_lines.csv',index=False)
a=out[out.measurement_status=='measured'].groupby(['date','frame','intensity_group']).agg(n=('fwhm_A','size'),median_fwhm_A=('fwhm_A','median'),median_R_proxy=('R_gaussian_proxy','median'),median_peak_per_s=('peak_per_s','median')).reset_index();a.to_csv(w/'focus_summary.csv',index=False)
print('Focus catalog lines:',len(catalog),'frames:',len(plan['comparison_ids']),'measured:',len(out[out.measurement_status=='measured']),'missing:',len(out[out.measurement_status!='measured']))
