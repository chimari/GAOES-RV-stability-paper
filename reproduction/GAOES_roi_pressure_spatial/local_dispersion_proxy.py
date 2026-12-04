#!/usr/bin/env python3
"""Approximate line-by-line dispersion in ROI rectangles from central-slice traces."""
from pathlib import Path
import re
import numpy as np,pandas as pd
from theory import refractive_index_humid,refractive_index_dry
R=Path(__file__).resolve().parent
rois={0:(100,399,200,499),1:(1800,2099,400,699),2:(100,399,3300,3599),3:(1800,2099,3100,3399),4:(700,999,1800,2099),5:(1200,1499,1800,2099)}
text=(R/'apApNight').read_text();lines=[]
for raw in (R/'ecpilot_ref.center').read_text().splitlines():
 q=raw.split()
 if len(q)!=8:continue
 try:ap,pix,w,lab,weight=int(q[0]),float(q[2]),float(q[3]),float(q[4]),float(q[7])
 except ValueError:continue
 if 1<=ap<=15 and 0<pix<4100:lines.append((ap,pix,w,lab,weight))
data=pd.DataFrame(lines,columns=['ap','pix','wave','lab','weight'])
def trace(ap,y):
 for block in re.split(r'(?m)^begin\s+aperture',text)[1:]:
  a=re.search(r'(?m)^\s*aperture\s+(\d+)',block)
  if not a or int(a.group(1))!=ap:continue
  x=re.search(r'(?m)^\s*center\s+([\d.\-]+)',block);m=re.search(r'(?m)^\s*curve\s+\d+\s*\n((?:\s+[-\d.Ee+]+\s*\n)+)',block)
  if not x or not m:return np.nan
  c=np.array([float(v) for v in m.group(1).split()]);assert c[0]==2
  return float(x.group(1))+np.polynomial.legendre.legval((2*y-c[2]-c[3])/(c[3]-c[2]),c[4:])
 return np.nan
out=[]
for ap in range(1,16):
 all_lines=data[(data.ap==ap)&(data.weight>0)]
 if len(all_lines)<5:continue
 poly=np.polyfit(all_lines.pix,all_lines.wave,2)
 for line in all_lines.itertuples(index=False):
  xp=trace(ap,line.pix);rx=xp+(49 if xp<=1024 else 149);ry=line.pix;disp=np.polyval(np.polyder(poly),line.pix)
  for roi,(x0,x1,y0,y1) in rois.items():
   if x0<=rx<=x1 and y0<=ry<=y1:
    vac=line.wave*refractive_index_dry(line.wave,1013.25,15.);n0=refractive_index_humid(vac,975,20,.5);n1=refractive_index_humid(vac,976,20,.5)
    out.append({'roi':roi,'aperture':ap,'raw_x_approx':rx,'raw_y_approx':ry,'wave_air_A':line.wave,'dispersion_A_per_pixel':disp,'theory_dy_pixel_per_hPa':line.wave*(n0/n1-1)/disp})
z=pd.DataFrame(out);z.to_csv(R/'roi_local_dispersion_proxy_lines.csv',index=False);agg=z.groupby('roi').agg(n_lines=('aperture','size'),n_apertures=('aperture','nunique'),median_wave_air_A=('wave_air_A','median'),median_disp_A_pixel=('dispersion_A_per_pixel','median'),theory_pixel_hPa=('theory_dy_pixel_per_hPa','median'),theory_min=('theory_dy_pixel_per_hPa','min'),theory_max=('theory_dy_pixel_per_hPa','max'));agg.to_csv(R/'roi_local_dispersion_proxy_summary.csv');print(agg.to_string())
