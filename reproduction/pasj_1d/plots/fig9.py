from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(__file__).resolve().parent
d=pd.read_csv(p/'data/selected_line_centers.csv')
plt.rcParams.update({'pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans'})
fig,axs=plt.subplots(3,1,sharex=True,figsize=(8,7),layout='constrained')
methods=[('raw_shift_ms','Uncorrected','#767676'),('residual_2d_rebuilt_ms','ROI $dy$ correction','#d77c32'),('residual_theory_rh50_ms','Pressure theory','#2675b5')]
bins=np.arange(-900,526,25)
for ax,w in zip(axs,[5905.5707,5557.0454,5205.1522]):
 a=d[np.isclose(d.lab_A,w)]; counts=[]
 for col,label,color in methods:
  v=a[col].dropna().to_numpy(); counts.append(len(v)); hist=np.histogram(v,bins=bins)[0]; assert hist.sum()==len(v), (w,col); ax.stairs(hist,bins,label=label,color=color,lw=1.5)
 assert len(set(counts))==1
 ax.set_yscale('log');ax.set_ylim(.8,400);ax.axvline(0,color='.5',lw=.7,ls=':');ax.grid(axis='y',alpha=.18);ax.set_ylabel('Pairs / 25 m s$^{-1}$');ax.text(.015,.92,f'{w:.4f} Å  |  {counts[0]} pairs',transform=ax.transAxes,va='top',fontsize=10,bbox=dict(facecolor='white',edgecolor='none',alpha=.85));ax.text(.985,.92, 'RMS: ' + ' / '.join(f'{np.sqrt(np.mean(a[c].dropna().to_numpy()**2)):.1f}' for c,_,_ in methods) + ' m/s',transform=ax.transAxes,ha='right',va='top',fontsize=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.85))
fig.legend(*axs[0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
axs[-1].set_xlabel('Target − reference line-center velocity [m s$^{-1}$]')
for ext in ('png','pdf'):fig.savefig(p/'figures'/f'line_center_shift_histogram.{ext}',dpi=180)
