#!/usr/bin/env python3
from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import Normalize
R=Path(__file__).resolve().parent
bounds={0:(100,399,200,499),1:(1800,2099,400,699),2:(100,399,3300,3599),3:(1800,2099,3100,3399),4:(700,999,1800,2099),5:(1200,1499,1800,2099)}
a=pd.read_csv(R/'roi_pressure_coefficients.csv');b=pd.read_csv(R/'roi_local_dispersion_proxy_summary.csv');z=a.merge(b,on='roi',validate='one_to_one');z['observed_minus_proxy']=z.coefficient_pixel_per_hPa-z.theory_pixel_hPa;z['observed_over_proxy']=z.coefficient_pixel_per_hPa/z.theory_pixel_hPa;z.to_csv(R/'roi_measured_vs_local_proxy.csv',index=False);print(z[['roi','n_lines','median_wave_air_A','coefficient_pixel_per_hPa','theory_pixel_hPa','observed_minus_proxy','observed_over_proxy']].to_string(index=False))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42});f,(ax,ay)=plt.subplots(1,2,figsize=(10,4.6),layout='constrained',gridspec_kw={'width_ratios':[1.0,1.35]});norm=Normalize(.064,.077);cmap=plt.get_cmap('viridis')
for row in z.itertuples():
 x0,x1,y0,y1=bounds[row.roi];ax.add_patch(Rectangle((x0,y0),x1-x0+1,y1-y0+1,facecolor=cmap(norm(row.coefficient_pixel_per_hPa)),edgecolor='black',lw=.8));ax.text((x0+x1)/2,(y0+y1)/2,f'{row.roi}',ha='center',va='center',color='white' if norm(row.coefficient_pixel_per_hPa)<.6 else 'black',fontsize=8,fontweight='bold')
ax.set(xlim=(0,2300),ylim=(4100,0),xlabel='Raw detector x [pixel]',ylabel='Raw detector y [pixel]',title='(a) Measured $dy$ response');ax.set_aspect('equal');cb=f.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),ax=ax,pad=.02,shrink=.75);cb.set_label(r'Measured [pixel hPa$^{-1}$]')
x=np.arange(6);y=z.coefficient_pixel_per_hPa;ay.errorbar(x-.07,y,yerr=[y-z.ci95_low,z.ci95_high-y],fmt='o',capsize=3,color='#3178a4',label='Measured: 95% date bootstrap');yy=z.theory_pixel_hPa;ay.errorbar(x+.07,yy,yerr=[yy-z.theory_min,z.theory_max-yy],fmt='s',capsize=3,color='#c46c2d',label='Local theoretical proxy: line range');ay.set_xticks(x,[f'ROI {i}' for i in range(6)]);ay.set(ylabel=r'$dy$ coefficient [pixel hPa$^{-1}$]',title='(b) Observed and local-dispersion proxy');ay.legend(frameon=False,fontsize=7.3,loc='lower left');ay.grid(alpha=.2,axis='y');ay.set_ylim(.057,.083)
for ext in ('pdf','png'):f.savefig(R/f'roi_pressure_measured_vs_local_proxy.{ext}',dpi=220)
