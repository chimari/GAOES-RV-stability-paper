"""Illustrate fitted Gaussian profiles; do not use as a measured-flux overlay."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

R=Path(__file__).resolve().parent
KEYS=['date','frame','aperture','lab_A']
WIDTH='fwhm_kms'
m=pd.read_csv(R/'data/selected_line_centers.csv',dtype={'date':str,'frame':str,'reference_id':str})
if len(sys.argv)>1:
    fits=pd.read_csv(sys.argv[1],dtype={'date':str,'frame':str})
    fits=fits[fits.measurement_status=='measured'][KEYS+[WIDTH]]
    q=m.merge(fits,on=KEYS,how='left',validate='1:1')
    ref=fits.rename(columns={'frame':'reference_id',WIDTH:'reference_fwhm_kms'})
    q=q.merge(ref,on=['date','reference_id','aperture','lab_A'],how='left',validate='many_to_one')
    q.to_csv(R/'data/selected_gaussian_fits.csv',index=False)
else:
    q=pd.read_csv(R/'data/selected_gaussian_fits.csv')
q=q.dropna(subset=[WIDTH,'reference_fwhm_kms'])
styles=[('raw_shift_ms','No correction'),('residual_2d_rebuilt_ms','Nearest ROI: $dy$ correction'),
        ('residual_theory_rh50_ms','Air refractivity: RH 50%')]
v=np.linspace(-7.,7.,281)
g=2*np.sqrt(2*np.log(2))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'pdf.fonttype':42})
fig,axs=plt.subplots(3,3,figsize=(7.0,4.58),sharex=True,sharey=True)
fig.subplots_adjust(left=.132,right=.989,bottom=.125,top=.805,wspace=.065,hspace=.10)
reference_style = {'color':'black','linewidth':1.25,'linestyle':(0,(0.85,1.8)),
                   'dash_capstyle':'round'}
fig.legend(handles=[Line2D([],[],label='Mean reference profile',**reference_style)],
           loc='upper center',bbox_to_anchor=(.5,.975),frameon=False,handlelength=2.8,
           borderaxespad=0,fontsize=8)
for row,((ap,wave),data) in enumerate(q.groupby(['aperture','lab_A'])):
    widths=data[WIDTH].to_numpy()/g
    ref_widths=data.reference_fwhm_kms.to_numpy()/g
    reference=np.exp(-.5*(v[None,:]/ref_widths[:,None])**2).mean(axis=0)
    print(wave,len(data))
    for col,(field,label) in enumerate(styles):
        ax=axs[row,col]
        shifts=data[field].to_numpy()
        profiles=np.exp(-.5*((v[None,:]-shifts[:,None]/1000)/widths[:,None])**2)
        colors=plt.get_cmap('turbo')(np.linspace(.05,.95,len(profiles)))
        colors[:,3]=.045
        ax.add_collection(LineCollection(np.stack([np.broadcast_to(v,profiles.shape),profiles],axis=-1),
                                         colors=colors,linewidths=.5,rasterized=True))
        ax.plot(v,reference,**reference_style,zorder=4)
        ax.axvline(0,color='.76',lw=.55,zorder=0)
        ax.set(xlim=(-7,7),ylim=(-.015,1.19),xticks=[-6,-4,-2,0,2,4,6],yticks=[0,.5,1])
        ax.tick_params(labelsize=7,pad=2)
        ax.grid(alpha=.15)
        ax.set_axisbelow(True)
        ax.text(.97,.95,f'Centre RMS {np.sqrt(np.mean(shifts**2)):.0f} m/s',
                ha='right',va='top',transform=ax.transAxes,fontsize=7.5)
        if row==0:
            # Keep the signed detector convention: increasing y lowers wavelength.
            scale = float(np.median(299792.458 * data.disp_A_per_pixel / wave))
            top_axis = ax.secondary_xaxis(
                'top', functions=(lambda vel, k=scale: vel/k, lambda pix, k=scale: pix*k))
            top_axis.set_xticks([-4,-2,0,2,4])
            top_axis.tick_params(labelsize=7,pad=1)
            pos=ax.get_position()
            fig.text((pos.x0+pos.x1)/2,.912,label,ha='center',va='center',fontsize=8.7)
        if col==0:
            ax.set_ylabel(f'{wave:.4f} Å\n(N = {len(data)})',fontsize=7.8,labelpad=3)
fig.text(.56,.857,r'Equivalent detector $\Delta y$ [pixel]',ha='center',va='center',fontsize=8)
fig.supylabel('Normalized Gaussian model',x=.014,fontsize=8.5)
fig.supxlabel('Velocity relative to nightly reference [km/s]',y=.035,fontsize=9)
for ext in ('pdf','png'):
    fig.savefig(R/'figures'/f'fig08_gaussian_fit_alternative.{ext}',dpi=220)
