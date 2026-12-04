import re,sys
from pathlib import Path
import numpy as np,pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.stats import median_abs_deviation
if len(sys.argv)!=2: raise SystemExit('Usage: python night_lines.py WORKSPACE')
D=Path(sys.argv[1]).resolve()
s=(D/'database/ecpilot_ref.center').read_text(); m=re.search(r'(?m)^\s*features\s+(\d+)\s*$',s)
if not m: raise RuntimeError('features block not found')
lines=s[m.end():].splitlines()[1:1+int(m.group(1))];rows=[]
for line in lines:
 p=line.split()
 if len(p)==8:
  a,order,pix,fit,lab,width,typ,weight=map(float,p)
  if weight>0: rows.append([int(a),pix,fit,lab])
ref=pd.DataFrame(rows,columns=['aperture','pixel','fit_wave','lab_wave']);print('lines',len(ref))
# retain isolated lines and avoid echelle edges
for a,g in ref.groupby('aperture'):
 idx=g.sort_values('lab_wave').index;w=ref.loc[idx,'lab_wave'].values;dist=np.minimum(np.r_[np.inf,np.diff(w)],np.r_[np.diff(w),np.inf]);ref.loc[idx,'isolated']=dist>0.30
ref=ref[ref.isolated.fillna(False)].copy()
files=sorted(D.glob('G*o_ecfw.fits'));res=[]
for path in files:
 with fits.open(path) as f:
  h=f[0].header; data=np.array(f[0].data,dtype=float)
  keys=sorted(k for k in h if re.fullmatch(r'WAT2_\d{3}',k));wat=''.join(str(h[k]).ljust(68) for k in keys);entries=re.findall(r'spec(\d+)\s*=\s*"([^"]+)"',wat)
  print(path.name,'spec',len(entries))
  for ap,desc in entries:
   ap=int(ap);x=desc.split(); start=float(x[3]); step=float(x[4]); count=int(float(x[5]));dtype=int(x[2]); assert dtype==0 and len(x)>=9
   for row in ref[ref.aperture==ap].itertuples():
    pix=(row.lab_wave-start)/step; j=int(round(pix)); n=data.shape[1]
    if not (10<j<min(n,count)-10):continue
    # close overlapping any wavelength list lines including rejected features avoided only accepted above
    xx=np.arange(j-6,j+7);yy=data[ap-1,xx];
    if not np.all(np.isfinite(yy)):continue
    bg=np.percentile(yy,15);amp=yy.max()-bg
    if amp<=0:continue
    def fun(z):
     b,m,A,c,sigma=z;return b+m*(xx-j)+A*np.exp(-.5*((xx-c)/sigma)**2)-yy
    z0=[bg,0,amp,float(j+np.argmax(yy)-6),1.8]
    try:
     z=least_squares(fun,z0,bounds=([-np.inf,-np.inf,0,j-4,0.7],[np.inf,np.inf,np.inf,j+4,5]),max_nfev=200).x
    except (ValueError,RuntimeError):continue
    b,m,A,c,sigma=z; rr=fun(z);noise=1.4826*median_abs_deviation(rr,scale=1)
    if A<8*max(noise,1e-6) or abs(c-j)>3.8 or not (.8<sigma<4.9):continue
    wobs=start+step*c;dv=299792458*(wobs/row.lab_wave-1)
    res.append([path.name,ap,row.lab_wave,wobs,dv,A,sigma,noise,h.get('OUT-PEND'),h.get('MJD')])
r=pd.DataFrame(res,columns=['file','aperture','lab_A','observed_A','v_ms','amp','sigma_pix','noise','p_end','mjd']);r.to_csv(D/'lines_raw.csv',index=False)
print(r.groupby('file').agg(n=('v_ms','size'),median=('v_ms','median'),mad=('v_ms',lambda x:1.4826*median_abs_deviation(x))).to_string())
piv=r.pivot_table(index=['aperture','lab_A'],columns='file',values='v_ms');print('paired',piv.dropna().shape)
for c in piv.columns:
 if c==piv.columns[0]:continue
 delta=(piv[c]-piv.iloc[:,0]).dropna();print(c,'n',len(delta),'median',delta.median(),'rms robust',1.4826*median_abs_deviation(delta))
