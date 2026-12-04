#!/usr/bin/env python3
"""Documented raw-coordinate ROI layout and a real GAOES-RV ThAr cutout."""
from pathlib import Path
import csv
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import AsinhNorm
from matplotlib.patches import Rectangle, ConnectionPatch
R=Path(__file__).resolve().parent

import json
z=np.load(R/'data/ROI4_GRA00016491_cutout.npz')['pixels'].astype(float)
h=json.loads((R/'data/ROI4_cutout_metadata.json').read_text())
if z.shape!=(300,300) or not np.isfinite(z).all() or h.get('SRCFILE')!='GRA00016491.fits':
 raise ValueError('Unexpected cutout data or provenance')
vmin,vmax=np.percentile(z,[5,99.8]);linear_width=60
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'pdf.fonttype':42,'savefig.dpi':300})
fig=plt.figure(figsize=(9.4,5.3),layout='constrained');gs=fig.add_gridspec(1,3,width_ratios=[.78,1,.05]);a=fig.add_subplot(gs[0]);b=fig.add_subplot(gs[1]);cbax=fig.add_subplot(gs[2]);
# Background shows retained columns from gaoes_overscan.cl as a geometry guide.
for x in (50,1174):a.add_patch(Rectangle((x-.5,0.5),1024,4102,fc='#f2f3f4',ec='#c5cbd0',lw=.65,zorder=0))
rois=[(100,399,200,499),(1800,2099,400,699),(100,399,3300,3599),(1800,2099,3100,3399),(700,999,1800,2099),(1200,1499,1800,2099)]
colors=['#356b94','#d16b29','#008c70','#b45c89','#c47d00','#665b9f']
for i,(x0,x1,y0,y1) in enumerate(rois):
 a.add_patch(Rectangle((x0-.5,y0-.5),300,300,fill=False,edgecolor=colors[i],linewidth=2.5 if i==4 else 1.5));a.text((x0+x1)/2,y0-55,f'{i}',ha='center',va='bottom',fontsize=9,color=colors[i],fontweight='bold')
# First ThAr frame on 2025-01-10 is GRA00016491; derive positions from its IRAF trace / line fit.
with (R/'data/selected_lines_20250110.csv').open(newline='') as f: selected=list(csv.DictReader(f))
assert len(selected)==3 and {v['date'] for v in selected}=={'20250110'}
line_specs={1:('#b54937',(310,2255),'5905.6 Å'),7:('#825592',(1160,3100),'5557.0 Å'),15:('#96710f',(1620,1340),'5205.2 Å')}
for v in selected:
 ap=int(v['aperture']);col,label_xy,label=line_specs[ap];px,py=float(v['raw_x']),float(v['raw_y'])
 a.scatter([px],[py],s=28,c=col,edgecolors='white',linewidths=.6,zorder=5)
 a.annotate(label,xy=(px,py),xytext=label_xy,color=col,fontsize=7.4,fontweight='bold',ha='left',va='center',arrowprops=dict(arrowstyle='-',lw=.7,color=col),bbox=dict(boxstyle='round,pad=.14',fc='white',ec='none',alpha=.8))
a.set(xlim=(-40,2340),ylim=(4160,-100),xlabel='Raw detector x [pixel]',ylabel='Raw detector y [pixel]',title='(a)  ROIs and selected ThAr lines');a.set_aspect('equal')
# Axes and direction arrows are in raw coordinates; y increases downward.
a.annotate('',xy=(1350,2580),xytext=(640,2580),arrowprops=dict(arrowstyle='->',color='#333',lw=1.2));a.text(995,2500,'cross-dispersion (+x)',ha='center',va='bottom',fontsize=7.3)
a.annotate('',xy=(640,3040),xytext=(640,2580),arrowprops=dict(arrowstyle='->',color='#333',lw=1.2));a.text(700,2910,'dispersion\n(+y)',ha='left',va='center',fontsize=7.3)
im=b.imshow(z,origin='upper',extent=[699.5,999.5,2099.5,1799.5],interpolation='nearest',cmap='gray',norm=AsinhNorm(linear_width=linear_width,vmin=vmin,vmax=vmax));b.set(xlabel='Raw detector x [pixel]',ylabel='Raw detector y [pixel]',title='(b)  ROI 4: ThAr, 2025-01-10, 120 s');b.set_aspect('equal');b.set_xticks([700,750,800,850,900,950,999]);b.set_yticks([1800,1850,1900,1950,2000,2050,2099]);cb=fig.colorbar(im,cax=cbax,label='Pixel value (asinh stretch)',ticks=[500,750,1000,1500]);cb.ax.set_yticklabels(['500','750','1000','1500']);
for ext in ['pdf','png']:fig.savefig(R/f'roi_layout_and_thar_image.{ext}')
print(f'{h["SRCFILE"]}: {h["DATE-OBS"]}, {h["EXPTIME"]} s; asinh display {vmin:.3f}–{vmax:.3f}, width={linear_width}')

