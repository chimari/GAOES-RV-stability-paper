from pathlib import Path
import re,sys,numpy as np,pandas as pd
from astropy.io import fits
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
if len(sys.argv)!=2: raise SystemExit('Usage: python aperture_grid.py WORKSPACE')
D=Path(sys.argv[1]).resolve();img=np.asarray(fits.getdata(D/'ApNight.fits'),float);s=(D/'database/apApNight').read_text();blocks=re.split(r'(?m)^begin\s+aperture',s)[1:];rows=[]
for j,b in enumerate(blocks):
 x0=float(re.search(r'(?m)^\s*center\s+([\d.\-]+)',b).group(1));m=re.search(r'(?m)^\s*curve\s+(\d+)\s*\n((?:\s+[-\d.Ee+]+\s*\n)+)',b);c=np.array([float(i) for i in m.group(2).split()]);assert c[0]==2
 for y in (1000,2051,3100):
  x=x0+np.polynomial.legendre.legval((2*y-c[2]-c[3])/(c[3]-c[2]),c[4:]);prof=np.nanmedian(img[y-13:y+12,:],axis=0);a=max(0,int(x)-65);z=min(img.shape[1],int(x)+66);xx=np.arange(a,z)+1;v=gaussian_filter1d(prof[a:z],1);v-=np.nanpercentile(v,10);pk,_=find_peaks(v,prominence=max(np.nanmax(v)*.08,1),distance=9);pk=pk[np.argsort(v[pk])[-5:]];pk=pk[np.argsort(xx[pk])];offset=xx[pk]-x;rows.append([j+1,y,x,len(pk),offset[len(offset)//2] if len(pk)==5 else np.nan,','.join(f'{i:.2f}' for i in offset)])
r=pd.DataFrame(rows,columns=['aperture','y','trace_x','n_peaks','middle_minus_trace','offsets']);r.to_csv(D/'aperture_grid.csv',index=False);print(r.groupby('y').agg(count=('n_peaks','size'),five=('n_peaks',lambda x:(x==5).sum()),min_middle=('middle_minus_trace','min'),max_middle=('middle_minus_trace','max')).to_string());print(r[r.n_peaks!=5].to_string(index=False))
