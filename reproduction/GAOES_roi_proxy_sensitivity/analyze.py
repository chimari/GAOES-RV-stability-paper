#!/usr/bin/env python3
"""ROI proxy sensitivity to identified lines and daily calibration solutions."""
import re
from pathlib import Path
import numpy as np
import pandas as pd
from theory import refractive_index_humid,refractive_index_dry

ROOT=Path(__file__).resolve().parent
NIGHTS=ROOT/'inputs/nights' if (ROOT/'inputs/nights').exists() else ROOT.parent/'lib_inputs/summary_1d/nights'
R={0:(100,399,200,499),1:(1800,2099,400,699),2:(100,399,3300,3599),3:(1800,2099,3100,3399),4:(700,999,1800,2099),5:(1200,1499,1800,2099)}
measured=pd.read_csv(ROOT/'measured.csv').sort_values('roi')
y=measured.coefficient_pixel_per_hPa.to_numpy()
rng=np.random.default_rng(20261206)

def analyze_day(d):
    text=(d/'database/apApNight').read_text(); blocks={}
    for block in re.split(r'(?m)^begin\s+aperture',text)[1:]:
        a=re.search(r'(?m)^\s*aperture\s+(\d+)',block)
        x=re.search(r'(?m)^\s*center\s+([\d.\-]+)',block)
        m=re.search(r'(?m)^\s*curve\s+\d+\s*\n((?:\s+[-\d.Ee+]+\s*\n)+)',block)
        if a and x and m:
            c=np.array([float(v) for v in m.group(1).split()])
            if c[0]!=2: raise ValueError('non-Legendre trace')
            blocks[int(a.group(1))]=(float(x.group(1)),c)
    lines=[]
    for raw in (d/'database/ecpilot_ref.center').read_text().splitlines():
        q=raw.split()
        if len(q)!=8: continue
        try: ap,pix,w,lab,weight=int(q[0]),float(q[2]),float(q[3]),float(q[4]),float(q[7])
        except ValueError: continue
        if 1<=ap<=15 and 0<pix<4100 and weight>0: lines.append((ap,pix,w))
    data=pd.DataFrame(lines,columns=['ap','pix','wave']);out=[]
    for ap in range(1,16):
        sub=data[data.ap==ap]
        if len(sub)<5 or ap not in blocks: continue
        poly=np.polyfit(sub.pix,sub.wave,2);center,c=blocks[ap]
        for v in sub.itertuples(index=False):
            xp=center+np.polynomial.legendre.legval((2*v.pix-c[2]-c[3])/(c[3]-c[2]),c[4:]); rx=xp+(49 if xp<=1024 else 149)
            disp=np.polyval(np.polyder(poly),v.pix)
            for roi,(x0,x1,y0,y1) in R.items():
                if x0<=rx<=x1 and y0<=v.pix<=y1:
                    vac=v.wave*refractive_index_dry(v.wave,1013.25,15.)
                    n0=refractive_index_humid(vac,975,20,.5);n1=refractive_index_humid(vac,976,20,.5)
                    out.append({'date':d.name,'roi':roi,'aperture':ap,'pixel':v.pix,'wave':v.wave,'proxy':v.wave*(n0/n1-1)/disp})
    return out

rows=[];fail=[]
for d in sorted(NIGHTS.iterdir()):
    if not ((d/'database/apApNight').is_file() and (d/'database/ecpilot_ref.center').is_file()): continue
    try: rows.extend(analyze_day(d))
    except (ValueError,IndexError,ZeroDivisionError) as e: fail.append({'date':d.name,'error':str(e)})
all_lines=pd.DataFrame(rows);all_lines.to_csv(ROOT/'daily_proxy_lines.csv',index=False)
daily=all_lines.groupby(['date','roi']).agg(proxy=('proxy','median'),n_lines=('proxy','size'),n_apertures=('aperture','nunique')).reset_index();daily.to_csv(ROOT/'daily_proxies.csv',index=False)
baseline=all_lines[all_lines.date=='20230802'].groupby('roi').proxy.median().reindex(range(6)).to_numpy()
np.testing.assert_allclose(baseline,measured.theory_pixel_hPa.to_numpy(),rtol=1e-8)
pv=daily.pivot(index='date',columns='roi',values='proxy').dropna().sort_index()
fit=[]
for date,row in pv.iterrows():
    a,b=np.polyfit(row.to_numpy(),y,1);fit.append({'date':date,'slope':a,'intercept':b})
fits=pd.DataFrame(fit);fits.to_csv(ROOT/'daily_proxy_regressions_fixed_measured.csv',index=False)
print('dates:',len(list(NIGHTS.iterdir())),'feature days:',daily.date.nunique(),'complete six:',len(pv),'failed:',len(fail))
print('slope baseline',np.polyfit(baseline,y,1),'daily p2.5,50,97.5:',fits.slope.quantile([.025,.5,.975]).to_numpy())
print('proxy range and quantiles');print(daily.groupby('roi').proxy.quantile([.025,.5,.975]).unstack().to_string())

base=all_lines[all_lines.date=='20230802'];medians=[]
for roi,g in base.groupby('roi'):
    values=g.proxy.to_numpy();boot=np.median(rng.choice(values,size=(10000,len(values)),replace=True),axis=1)
    # Resample aperture groups as clusters; within each, retain all lines.
    groups=[h.proxy.to_numpy() for _,h in g.groupby('aperture')]; cluster=np.array([np.median(np.concatenate([groups[i] for i in rng.integers(0,len(groups),len(groups))])) for _ in range(10000)])
    medians.append({'roi':roi,'n_lines':len(values),'n_apertures':len(groups),'original':np.median(values),'line_boot_p025':np.quantile(boot,.025),'line_boot_p975':np.quantile(boot,.975),'cluster_p025':np.quantile(cluster,.025),'cluster_p975':np.quantile(cluster,.975)})
boot=pd.DataFrame(medians);boot.to_csv(ROOT/'baseline_line_sensitivity.csv',index=False);print('baseline line sensitivity');print(boot.to_string(index=False))
loo=[]
for roi in range(6):
    mask=np.arange(6)!=roi;a,b=np.polyfit(baseline[mask],y[mask],1);loo.append({'omitted_roi':roi,'slope':a,'intercept':b})
pd.DataFrame(loo).to_csv(ROOT/'leave_one_roi_out.csv',index=False);print('leave one ROI out');print(pd.DataFrame(loo).to_string(index=False))
pd.DataFrame(fail,columns=['date','error']).to_csv(ROOT/'failures.csv',index=False)
