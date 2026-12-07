from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
res = pd.read_csv(ROOT/'data/pseudo_stellar_thar_results.csv')
out = pd.read_csv(ROOT/'data/bracket_rms_summary.csv').set_index('sample').loc[
    ['all','without_20260206']].reset_index()

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42});fig,(ax,bx)=plt.subplots(1,2,figsize=(10,4),layout='constrained');
for c,l,color in [('theory_ms','Pressure theory','#1875ad'),('bracket_ms','ThAr interpolation','#b86429'),('hybrid_ms','Pressure + residual','#388456')]:
 ax.scatter(res.bracket_hours,res[c],s=13,alpha=.35,label=l,color=color)
ax.text(.02,.98,'(a)',transform=ax.transAxes,va='top',ha='left',fontweight='bold',bbox=dict(facecolor='white',edgecolor='none',alpha=.8));ax.axhline(0,color='.3',lw=.6);ax.set(xlabel='First-to-last ThAr separation [h]',ylabel='Residual shift [m s$^{-1}$]');ax.legend(frameon=False,fontsize=8,loc='upper left',bbox_to_anchor=(.04,.97));ax.grid(alpha=.18)
labels=['All pairs','Equal dates','Equal dates,\nexcluding 2026-02-06']; xx=np.arange(3);width=.22
for j,(c,l,color) in enumerate([('theory_ms','Pressure theory','#1875ad'),('bracket_ms','ThAr interpolation','#b86429'),('hybrid_ms','Pressure + residual','#388456')]):
 vals=[out.iloc[0][c+'_pair_rms'],out.iloc[0][c+'_date_rms'],out.iloc[1][c+'_date_rms']];bx.bar(xx+(j-1)*width,vals,width=width,label=l,color=color)
 for x,v in zip(xx+(j-1)*width,vals):bx.text(x,v+.8,f'{v:.1f}',ha='center',fontsize=8)
bx.text(.02,.98,'(b)',transform=bx.transAxes,va='top',ha='left',fontweight='bold');bx.set_xticks(xx,labels);bx.set(ylabel='Zero-centered RMS [m s$^{-1}$]');bx.grid(axis='y',alpha=.18);bx.set_axisbelow(True)
for ext in ['pdf','png']:fig.savefig(ROOT/'figures'/f'thar_bracket_validation.{ext}',dpi=180)
