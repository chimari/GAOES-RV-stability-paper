from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parent
bounds={0:(100,399,200,499),1:(1800,2099,400,699),2:(100,399,3300,3599),3:(1800,2099,3100,3399),4:(700,999,1800,2099),5:(1200,1499,1800,2099)}
z=pd.read_csv(R/'roi_local_dispersion_proxy_lines.csv');rows=[]
for margin in [0,1,5,10,20]:
 for roi,g in z.groupby('roi'):
  x0,x1,y0,y1=bounds[roi];dist=pd.concat([g.raw_x_approx-x0,x1-g.raw_x_approx,g.raw_y_approx-y0,y1-g.raw_y_approx],axis=1).min(axis=1);q=g[dist>=margin];rows.append({'roi':roi,'margin_pixel':margin,'n_lines':len(q),'theory_pixel_per_hPa_median':q.theory_dy_pixel_per_hPa.median()})
result=pd.DataFrame(rows);result.to_csv(R/'roi_theory_margin_sensitivity.csv',index=False);print(result.to_string(index=False))
