from pathlib import Path
import re,sys,numpy as np,pandas as pd
from astropy.io import fits
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
import matplotlib.pyplot as plt
if len(sys.argv)!=2: raise SystemExit('Usage: python aperture_check.py WORKSPACE')
D=Path(sys.argv[1]).resolve()
s=(D/'database/apApNight').read_text();blocks=re.split(r'(?m)^begin\s+aperture',s)[1:];img=np.array(fits.getdata(D/'ApNight.fits'),dtype=float)
fig,axes=plt.subplots(5,3,figsize=(13,13),layout='constrained');records=[]
for j,b in enumerate(blocks):
 x0=float(re.search(r'(?m)^\s*center\s+([\d.\-]+)',b).group(1));v=re.search(r'(?m)^\s*curve\s+(\d+)\s*\n((?:\s+[-\d.Ee+]+\s*\n)+)',b);c=np.array([float(i) for i in v.group(2).split()]);
 if int(c[0])!=2:raise ValueError('not legendre')
 y=2051.;coord=(2*y-c[2]-c[3])/(c[3]-c[2]);shift=np.polynomial.legendre.legval(coord,c[4:]);x=x0+shift
 # oversampled profile local 25 detector rows median
 yidx=2050;prof=np.nanmedian(img[yidx-12:yidx+13,:],axis=0);a=max(0,int(x)-65);z=min(img.shape[1],int(x)+66);xx=np.arange(a,z)+1;v1=gaussian_filter1d(prof[a:z],1);v1-=np.nanpercentile(v1,10);pk,_=find_peaks(v1,prominence=max(np.nanmax(v1)*.08,1),distance=9);pk=pk[np.argsort(v1[pk])[-5:]];pk=pk[np.argsort(xx[pk])];dist=xx[pk]-x;middle=dist[len(dist)//2] if len(dist)==5 else np.nan
 records.append([j+1,x0,shift,x,len(pk),middle,','.join(f'{i:.2f}' for i in dist)])
 ax=axes.flat[j];ax.plot(xx-x,v1,lw=.8);ax.axvline(0,color='red',lw=.8);ax.plot(dist,v1[pk],'.',color='black');ax.set_title(f'Order aperture {j+1}',fontsize=9);ax.grid(alpha=.15);ax.set_xlim(-65,65)
fig.supxlabel('Pixel from aperture trace (y = 2051)');fig.supylabel('Median flat signal (arbitrary scale)');fig.savefig(D/'aperture_profiles.pdf');fig.savefig(D/'aperture_profiles.png',dpi=150)
r=pd.DataFrame(records,columns=['aperture','center_db','trace_offset','trace_x','n_peaks','middle_minus_trace','peak_offsets']);r.to_csv(D/'aperture_profiles.csv',index=False);print(r.to_string(index=False))
