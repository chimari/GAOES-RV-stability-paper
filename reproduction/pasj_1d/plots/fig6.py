from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent
OUT=R/'figures'
d=pd.read_csv(R/'data/GAOES_604_pairs.csv')
ref=pd.read_csv(R/'data/reference_line_local_dispersion.csv')
refscale=float(np.median(299792458.0*ref.disp_A_per_pixel/ref.lab_A))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42})
x=d.delta_pressure_hPa.to_numpy();y=d.uncorrected_median_ms.to_numpy();theory=d.humid50_theory_median_ms.to_numpy();res=d.humid50_residual_median_ms.to_numpy()
beta=np.dot(x,y)/np.dot(x,x);beta_t=np.dot(x,theory)/np.dot(x,x); rms=lambda x:float(np.sqrt(np.mean(x*x)))
fig,axs=plt.subplots(1,2,figsize=(12.1,4.7),constrained_layout=True,sharex=True)
axs[0].scatter(x,y,s=10,c='#227d9c',alpha=.45,edgecolors='none',rasterized=True); xx=np.array([min(x)-.2,max(x)+.2]);axs[0].plot(xx,beta*xx,c='#224c76',lw=1.5,label=f'Observed: {beta:.2f} m s$^{{-1}}$ hPa$^{{-1}}$');axs[0].plot(xx,beta_t*xx,c='#e07732',lw=1.5,ls='--',label=f'Theory: {beta_t:.2f} m s$^{{-1}}$ hPa$^{{-1}}$');axs[0].legend(loc='lower left',fontsize=8,frameon=False)
axs[1].scatter(x,res,s=10,c='#27a59c',alpha=.45,edgecolors='none',rasterized=True);axs[1].axhline(0,color='0.4',lw=.8)
for ax,lab,rr in zip(axs,['(a) Before correction','(b) After theoretical correction'],[rms(y),rms(res)]):
 sec=ax.secondary_yaxis('right',functions=(lambda vel:vel/refscale,lambda pix:pix*refscale));sec.set_ylabel('Equivalent $dy$ (pixel)\n(5557 Å reference)',fontsize=8);sec.tick_params(labelsize=8)
 ax.set_title(lab,loc='left',fontweight='bold');ax.set_xlabel(r'$P_{\rm target} - P_{\rm reference}$ (hPa)');ax.grid(alpha=.2);ax.text(.97,.96,f'RMS = {rr:.1f} m s$^{{-1}}$',transform=ax.transAxes,ha='right',va='top',fontsize=9)
axs[0].set_ylabel(r'Frame-median line shift (m s$^{-1}$)');axs[1].set_ylabel(r'Pressure-corrected residual (m s$^{-1}$)');fig.suptitle('120 s ThAr: 604 pairs in 331 date directories (RH 50% assumed)',fontsize=11)
fig.savefig(OUT/'nightly_thar_pressure_before_after.pdf');fig.savefig(OUT/'nightly_thar_pressure_before_after.png',dpi=220);plt.close(fig)
