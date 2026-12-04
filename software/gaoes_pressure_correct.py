#!/usr/bin/env python3
"""Pressure correction for GAOES-RV IRAF equispec linear, air-wavelength 1D FITS."""
from __future__ import annotations
import argparse, math, re, sys
from pathlib import Path
import numpy as np
from astropy.io import fits

C_MS=299792458.0
ID_RE=re.compile(r'(?<!\d)(\d{8})(?!\d)')
class CorrectionError(Exception): pass

def number(header,key):
    try:
        val=header[key]
        if isinstance(val,(bool,np.bool_)): raise ValueError('boolean')
        f=float(val)
        if not math.isfinite(f): raise ValueError('non-finite')
        return f
    except (KeyError,ValueError,TypeError,OverflowError):
        raise CorrectionError(f'Missing or invalid FITS header {key}')

def pressure(header,description):
    ps=number(header,'OUT-PSTR');pe=number(header,'OUT-PEND')
    if not (800<=ps<=1100 and 800<=pe<=1100):
        raise CorrectionError(f'{description}: OUT-PSTR/OUT-PEND outside 800–1100 hPa: {ps}, {pe}')
    return ps,pe,(ps+pe)/2

def header_ref_id(header):
    matches=[]
    for k in ('G_THAR2D','G_THAR1D'):
        v=header.get(k)
        if v is not None:
            m=ID_RE.findall(str(v))
            if len(m)!=1: raise CorrectionError(f'Cannot identify unique reference ID in {k}={v!r}')
            matches.append((k,m[0]))
    if not matches: raise CorrectionError('No G_THAR2D/G_THAR1D reference ID in target; cannot verify the actual ThAr')
    if len({x[1] for x in matches})!=1: raise CorrectionError(f'Conflicting target ThAr IDs: {matches}')
    return matches[0][1]

def actual_ref_id(header,path):
    ids=[]
    for k in ('FRAMEID','EXP-ID'):
        v=header.get(k)
        if v is not None:
            m=ID_RE.findall(str(v))
            if len(m)!=1: raise CorrectionError(f'Cannot identify unique reference ID in {k}={v!r}')
            ids.append((k,m[0]))
    m=re.fullmatch(r'GRA(\d{8})\.fits(?:\.fz|\.gz)?',path.name,re.I)
    if m: ids.append(('filename',m.group(1)))
    if not ids: raise CorrectionError('Cannot verify ThAr ID from FRAMEID, EXP-ID, or GRA########.fits filename')
    if len({x[1] for x in ids})!=1: raise CorrectionError(f'Conflicting input ThAr identifiers: {ids}')
    return ids[0][1]

def resolve_reference(path,root,fid):
    if path is not None:
        p=path.expanduser()
        if not p.is_file(): raise CorrectionError(f'ThAr file does not exist: {p}')
        return p.resolve()
    root=root.expanduser()
    if not root.is_dir(): raise CorrectionError(f'Data root is not a directory: {root}')
    # Unique exposure IDs are searched across date directories; never choose an arbitrary duplicate.
    matches=sorted({p.resolve() for p in root.glob(f'[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]/GRA{fid}.fits') if p.is_file()})
    if not matches: raise CorrectionError(f'ThAr GRA{fid}.fits not found in YYYYMMDD directories under {root}; pass --thar explicitly')
    if len(matches)>1: raise CorrectionError(f'Multiple ThAr files found for GRA{fid}: '+', '.join(map(str,matches))+'; pass --thar explicitly')
    return matches[0]

def refractive_index(vac_A,p_hpa,t_c,rh):
    lam=np.asarray(vac_A,dtype=float)/1e4
    if np.any((lam<0.4)|(lam>0.9)): raise CorrectionError('This implementation accepts only 4000–9000 Å (vacuum)')
    p=p_hpa*760/1013.25;t=t_c;s=1/(lam*lam)
    dry=(64.328+29498.1/(146-s)+255.4/(41-s))*1e-6*p*(1+(1.049-0.0157*t)*1e-6*p)/(720.883*(1+0.003661*t))
    saturation=6.1121*np.exp((18.678-t/234.5)*t/(257.14+t))
    f=rh*saturation*760/1013.25
    water=(.0624-.000680/(lam*lam))/(1+.003661*t)*f*1e-6
    return 1+dry-water

def air_to_vacuum(air_A):
    air=np.asarray(air_A,dtype=float);vac=air*1.00028
    for _ in range(4): vac=air*refractive_index(vac,1013.25,15.0,0.0)
    return vac

def predicted_velocity(air_A,p_ref,p_target,t_c,rh):
    vac=air_to_vacuum(air_A)
    return C_MS*(refractive_index(vac,p_ref,t_c,rh)/refractive_index(vac,p_target,t_c,rh)-1)

def linear_wcs(header,n):
    if header.get('GAPCORR') is not None: raise CorrectionError('GAPCORR already present; refusing a second correction')
    if str(header.get('CTYPE1','')).strip().upper() not in ('LINEAR','AWAV'):
        raise CorrectionError('Only 1D linear IRAF wavelength axes (CTYPE1=LINEAR/AWAV) are supported')
    if number(header,'DC-FLAG')!=0: raise CorrectionError('DC-FLAG must be 0 (linear wavelength, not log)')
    if 'LTM1_1' in header and not math.isclose(number(header,'LTM1_1'),1.0,abs_tol=1e-12): raise CorrectionError('Non-identity IRAF LTM1_1 is unsupported')
    if 'LTV1' in header and not math.isclose(number(header,'LTV1'),0.0,abs_tol=1e-12): raise CorrectionError('Nonzero IRAF LTV1 is unsupported')
    wat=' '.join(str(v) for k,v in header.items() if k.startswith('WAT1_')).lower()
    if 'units=angstroms' not in wat and str(header.get('CUNIT1','')).strip().lower() not in ('angstrom','angstroms','ang','aa'):
        raise CorrectionError('Angstrom units are not explicitly confirmed by WAT1 or CUNIT1')
    if 'wtype=linear' not in wat: raise CorrectionError('Only IRAF equispec WAT1 wtype=linear is supported')
    w0=str(header.get('WAT0_001','')).lower()
    if 'system=equispec' not in w0: raise CorrectionError('Only IRAF equispec is supported (not multispec)')
    if any(k.startswith(('WAT2_','PC1_','CD1_2','CD2_','PV1_','PS1_')) for k in header):
        raise CorrectionError('Unsupported multidimensional/nonlinear WCS keywords')
    specsys=str(header.get('SPECSYS','')).strip().upper()
    if specsys and specsys not in ('TOPOCENT','TOPOCENTRIC'): raise CorrectionError(f'Unsupported wavelength frame SPECSYS={specsys}')
    crval=number(header,'CRVAL1');crpix=number(header,'CRPIX1')
    cd=number(header,'CD1_1') if 'CD1_1' in header else number(header,'CDELT1')
    if 'CD1_1' in header and 'CDELT1' in header:
        alt=number(header,'CDELT1')
        if not math.isclose(cd,alt,rel_tol=1e-10,abs_tol=1e-14): raise CorrectionError('CD1_1 and CDELT1 disagree')
    if cd==0: raise CorrectionError('Wavelength dispersion is zero')
    axis=crval+(np.arange(n,dtype=float)+1-crpix)*cd
    if not np.isfinite(axis).all() or np.any((axis<4000)|(axis>8900)):
        raise CorrectionError('Wavelength axis is invalid or outside supported range 4000–8900 Å')
    return crval,crpix,cd,axis

def run(args):
    src=args.input.expanduser().resolve()
    if not src.is_file(): raise CorrectionError(f'Input file not found: {src}')
    if not args.confirm_topocentric_air: raise CorrectionError('Confirm that the input wavelength is topocentric air by adding --confirm-topocentric-air')
    if not (18<=args.temperature_c<=30): raise CorrectionError('--temperature-c must be in 18–30 °C')
    if not (0<=args.rh<=100): raise CorrectionError('--rh must be in 0–100 percent')
    if not math.isfinite(args.empirical_coefficient) or not (-200 <= args.empirical_coefficient <= 0): raise CorrectionError('--empirical-coefficient must be finite and in -200–0 m/s/hPa')
    output=(args.output.expanduser() if args.output else src.with_name(src.stem+'_pcorr.fits')).resolve()
    if output==src: raise CorrectionError('Output must differ from input')
    if output.exists(): raise CorrectionError(f'Output already exists; refusing overwrite: {output}')
    if not output.parent.is_dir(): raise CorrectionError(f'Output directory does not exist: {output.parent}')
    with fits.open(src,memmap=False) as hdu:
        if len(hdu)!=1 or hdu[0].data is None or hdu[0].data.ndim!=1: raise CorrectionError('Input must be a single-HDU 1D spectrum')
        h=hdu[0].header; instrument=str(h.get('INSTRUME','')).strip().upper()
        if instrument!='GAOES-RV': raise CorrectionError(f'Expected INSTRUME=GAOES-RV; got {instrument!r}')
        crval,crpix,cd,axis=linear_wcs(h,len(hdu[0].data));fid=header_ref_id(h)
        pts,pte,pt=pressure(h,'Target spectrum')
        ref=resolve_reference(args.thar,args.data_root,fid)
        if ref==src or ref==output: raise CorrectionError('ThAr input must differ from spectrum and output')
        with fits.open(ref,memmap=False,do_not_scale_image_data=True) as refhdu:
            rh=refhdu[0].header;rid=actual_ref_id(rh,ref)
            if rid!=fid: raise CorrectionError(f'ThAr ID mismatch: target identifies GRA{fid}, supplied ThAr identifies GRA{rid}')
            typ=str(rh.get('DATA-TYP',rh.get('DATA_TYP',''))).strip().upper()
            if typ!='COMPARISON': raise CorrectionError(f'ThAr header DATA-TYP is {typ!r}, expected COMPARISON')
            obj=str(rh.get('OBJECT','')).strip().upper()
            if 'THAR' not in obj.replace('-','').replace(' ',''): raise CorrectionError(f'ThAr header OBJECT not recognized: {obj!r}')
            pr_s,pr_e,pr=pressure(rh,'ThAr')
        pivot=(axis[0]+axis[-1])/2
        theoretical_pred=predicted_velocity(axis,pr,pt,args.temperature_c,args.rh/100)
        theoretical_vp=float(predicted_velocity(pivot,pr,pt,args.temperature_c,args.rh/100))
        empirical_vp=args.empirical_coefficient*(pt-pr)
        pred=theoretical_pred if args.method=='theory' else np.full_like(axis,empirical_vp)
        vp=theoretical_vp if args.method=='theory' else empirical_vp
        scale=1-vp/C_MS
        # Compare applied linear-axis approximation against the paper's pointwise first-order model.
        exact=axis*(1-pred/C_MS)
        approx=axis*scale
        err=float(np.max(np.abs(C_MS*(approx/exact-1))))
        newcrval=crval*scale;newcd=cd*scale
        print(f'Target: {src}\nReference: {ref} (GRA{fid})')
        print(f'Target pressure: {pts:.3f}, {pte:.3f}; mean {pt:.3f} hPa')
        print(f'ThAr pressure:   {pr_s:.3f}, {pr_e:.3f}; mean {pr:.3f} hPa')
        print(f'Delta P (target - ThAr): {pt-pr:+.3f} hPa; room T={args.temperature_c:g} C, RH={args.rh:g}% (assumed)')
        print(f'Axis: {axis[0]:.4f}–{axis[-1]:.4f} Å; pivot {pivot:.4f} Å')
        print(f'Theory apparent velocity at pivot:    {theoretical_vp:+.6f} m/s')
        print(f'Empirical apparent velocity:           {empirical_vp:+.6f} m/s (coefficient {args.empirical_coefficient:+.4f} m/s/hPa)')
        print(f'Selected method: {args.method}; applied apparent velocity: {vp:+.6f} m/s; wavelength scale: {scale:.13f}')
        print(f'Maximum wavelength-dependent approximation difference: {err:.6f} m/s')
        print(f'Output: {output}' + (' (dry run; not written)' if args.dry_run else ''))
        if args.dry_run: return
        h['GAPCORR']=(('FILIP82' if args.method=='theory' else 'EMPIRIC'),'GAOES pressure correction; fixed pivot')
        h['GAPTHDV']=(theoretical_vp,'Theory apparent drift at pivot [m/s]')
        h['GAPEMDV']=(empirical_vp,'Empirical apparent drift [m/s]')
        h['GAPCOEF']=(args.empirical_coefficient,'Empirical coefficient [m/s/hPa]')
        h['GAPREF']=(f'GRA{fid}','Reference ThAr exposure ID')
        h['GAPFILE']=(ref.name,'Reference ThAr filename')
        h['GAPPRS']=(pr_s,'ThAr OUT-PSTR [hPa]');h['GAPPRE']=(pr_e,'ThAr OUT-PEND [hPa]')
        h['GAPTRS']=(pts,'Target OUT-PSTR [hPa]');h['GAPTRE']=(pte,'Target OUT-PEND [hPa]')
        h['GAPDELP']=(pt-pr,'Mean target minus ThAr pressure [hPa]')
        h['GAPTEMP']=(args.temperature_c,'Assumed spectrograph room T [C]')
        h['GAPRH']=(args.rh,'Assumed constant relative humidity [%]')
        h['GAPPIV']=(pivot,'Linear-axis pivot air wavelength [Angstrom]')
        h['GAPDV']=(vp,'Predicted apparent drift at pivot [m/s]')
        h['GAPSCALE']=(scale,'Applied wavelength multiplication factor')
        h['GAPERR']=(err,'Max constant-scale approximation error [m/s]')
        h['GAPCV0']=(crval,'Pre-correction CRVAL1');h['GAPCD0']=(cd,'Pre-correction CD1_1 or CDELT1')
        h['CRVAL1']=newcrval
        if 'CD1_1' in h:h['CD1_1']=newcd
        if 'CDELT1' in h:h['CDELT1']=newcd
        h.add_history('GAOES pressure correction: reference ID, mean pressures, T, RH and scale in GAP* keywords.')
        h.add_history('Topocentric air wavelength assumed; linear scale at pivot; original flux unresampled.')
        # Astropy refuses to overwrite; original files are never modified.
        hdu.writeto(output,overwrite=False,checksum=True,output_verify='exception')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path,help='Reduced ecfw_1d.fits spectrum')
    p.add_argument('--thar',type=Path,help='Actual raw reference ThAr FITS; verified against G_THAR2D/G_THAR1D')
    p.add_argument('--data-root',type=Path,default=Path.home()/'storage/GAOES-RV',help='Root of YYYYMMDD/GRA########.fits; ignored if --thar is given')
    p.add_argument('--output',type=Path,help='New output FITS (default: input name + _pcorr.fits)')
    p.add_argument('--temperature-c',type=float,default=20.0,help='Assumed room temperature, C (default 20; use the appropriate setpoint)')
    p.add_argument('--rh',type=float,default=50.0,help='Assumed constant RH in percent (default 50)')
    p.add_argument('--confirm-topocentric-air',action='store_true',help='Required: confirm input axis is uncorrected topocentric air wavelength')
    p.add_argument('--method',choices=('theory','empirical'),default='theory',help='Applied correction (default: theory; empirical is exploratory)')
    p.add_argument('--empirical-coefficient',type=float,default=-89.0,help='Empirical velocity coefficient in m/s/hPa (default -89.0; sample-specific)')
    p.add_argument('--dry-run',action='store_true',help='Print correction and validation only')
    args=p.parse_args()
    try:run(args)
    except (CorrectionError,OSError,ValueError) as e:print(f'ERROR: {e}',file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
