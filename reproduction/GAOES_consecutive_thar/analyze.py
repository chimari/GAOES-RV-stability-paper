#!/usr/bin/env python3
"""Retrospective adjacent accepted ThAr triplets; line-level matched residuals."""
from pathlib import Path
import numpy as np
import pandas as pd
from theory import refractive_index_dry, humid_velocity

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'inputs' if (ROOT / 'inputs').exists() else ROOT.parent / 'GAOES_thar_bracket_validation' / 'inputs'
pairs = pd.read_csv(SRC / 'pairs_pressure_rate.csv', dtype={'date': str, 'frame': str, 'reference_id': str})
out, excluded = [], []
for date, group in pairs.groupby('date', sort=True):
    g = group.sort_values('target_mid_mjd_from_endpoints')
    if len(g) < 2:
        continue
    ref = g.iloc[0]
    if g.reference_id.nunique() != 1 or not np.allclose(g.reference_mid_mjd_from_endpoints, ref.reference_mid_mjd_from_endpoints) or not np.allclose(g.reference_pressure_mean_hPa, ref.reference_pressure_mean_hPa) or not np.allclose(g.nominal_room_C,ref.nominal_room_C):
        raise ValueError(f'inconsistent reference {date}')
    exposures = [{'frame':str(ref.reference_id), 't':float(ref.reference_mid_mjd_from_endpoints), 'p':float(ref.reference_pressure_mean_hPa), 'ref':True}]
    exposures += [{'frame':str(r.frame), 't':float(r.target_mid_mjd_from_endpoints), 'p':float(r.pressure_mean_hPa), 'ref':False} for _,r in g.iterrows()]
    path=SRC/'nights'/date/'line_comparison.csv'
    if not path.exists():
        excluded.append({'date':date,'reason':'missing line data'}); continue
    lines=pd.read_csv(path,dtype={'frame':str},usecols=['frame','aperture','lab_A','uncorrected_ms'])
    if lines.duplicated(['frame','aperture','lab_A']).any():
        raise ValueError(f'duplicate lines {date}')
    def get(frame, col):
        return lines[lines.frame == frame][['aperture','lab_A','uncorrected_ms']].rename(columns={'uncorrected_ms':col})
    for l,m,r in zip(exposures,exposures[1:],exposures[2:]):
        if not l['t'] < m['t'] < r['t'] or not np.isfinite([l['p'],m['p'],r['p']]).all():
            excluded.append({'date':date,'mid':m['frame'],'reason':'invalid time or pressure'});continue
        z=get(m['frame'],'vm').merge(get(r['frame'],'vr'),on=['aperture','lab_A'],validate='one_to_one')
        if l['ref']:
            z['vl']=0.0
        else:
            z=z.merge(get(l['frame'],'vl'),on=['aperture','lab_A'],validate='one_to_one')
        z=z.dropna()
        if len(z)<20:
            excluded.append({'date':date,'mid':m['frame'],'reason':'fewer than 20 matched lines'});continue
        alpha=(m['t']-l['t'])/(r['t']-l['t'])
        vac=z.lab_A.to_numpy()*refractive_index_dry(z.lab_A.to_numpy(),1013.25,15.)
        pm=humid_velocity(vac,l['p'],m['p'],float(ref.nominal_room_C),.5,.5)
        pr=humid_velocity(vac,l['p'],r['p'],float(ref.nominal_room_C),.5,.5)
        vm=z.vm.to_numpy()-z.vl.to_numpy(); vr=z.vr.to_numpy()-z.vl.to_numpy()
        out.append({'date':date,'left':l['frame'],'middle':m['frame'],'right':r['frame'],'left_is_first':l['ref'],'span_h':24*(r['t']-l['t']),'alpha':alpha,'lines':len(z),'left_p_hpa':l['p'],'middle_p_hpa':m['p'],'right_p_hpa':r['p'],'raw_ms':np.median(vm),'theory_ms':np.median(vm-pm),'interpolation_ms':np.median(vm-alpha*vr),'hybrid_ms':np.median(vm-pm-alpha*(vr-pr))})
res=pd.DataFrame(out);res.to_csv(ROOT/'triplets.csv',index=False);pd.DataFrame(excluded).to_csv(ROOT/'excluded.csv',index=False)
cols=['raw_ms','theory_ms','interpolation_ms','hybrid_ms']
def summary(g,label):
    d={'sample':label,'triplets':len(g),'dates':g.date.nunique()}
    for c in cols:
        d[c+'_triplet_rms']=np.sqrt(np.mean(g[c]**2));d[c+'_date_rms']=np.sqrt(g.assign(sq=g[c]**2).groupby('date').sq.mean().mean())
    return d
samples=[('all',res),('0-2 h',res[res.span_h<=2]),('2-5 h',res[(res.span_h>2)&(res.span_h<=5)]),('5-10 h',res[(res.span_h>5)&(res.span_h<=10)]),('>10 h',res[res.span_h>10]),('middle 20-80%',res[res.alpha.between(.2,.8)]),('excluding 20260206',res[res.date!='20260206'])]
s=pd.DataFrame([summary(g,n) for n,g in samples if len(g)]);s.to_csv(ROOT/'summary.csv',index=False)
print(s.to_string(index=False));print('excluded',len(excluded),'matching lines',res.lines.min(),res.lines.max())
rng=np.random.default_rng(20261204)
sq=res.assign(**{c:res[c]**2 for c in cols}).groupby('date')[cols].mean().to_numpy()
boot=np.sqrt(sq[rng.integers(0,len(sq),size=(5000,len(sq)))].mean(axis=1))
for i in (2,3):
    x=boot[:,1]-boot[:,i]
    print(cols[1],'-',cols[i],'date bootstrap 95%',np.quantile(x,[.025,.975]))
