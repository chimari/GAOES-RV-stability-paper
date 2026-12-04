#!/usr/bin/env python3
"""Pilot using system PyRAF, executed inside a fresh isolated workspace."""
import os, sys, traceback, re, hashlib, json
from pathlib import Path
import shutil

if len(sys.argv)!=3: raise SystemExit('Usage: /usr/bin/python3 worker.py PLAN_JSON NEW_WORKSPACE')
plan=json.loads(Path(sys.argv[1]).read_text())
if plan.get('status') != 'ready': raise SystemExit('Plan is not ready; inspect preflight report')
DATA=Path(plan['data_dir'])
REF=Path('/home/taji/IRAF/GAOES-RV_ql')
PKG=Path('/home/taji/IRAF/hds_iraf')
IDS=tuple(plan['comparison_ids'])
FLATS=tuple(plan['flat_ids'])
if len(IDS)<1 or len(FLATS)!=20: raise SystemExit('Plan must have at least 1 ThAr and 20 flats')
FILES=('Ap.GAOES-RV.f8.fits','Flat.GAOES-RV.f8.sc.nm.fits','ThAr.GAOES-RV.f8.center.fits')
DB=('apAp.GAOES-RV.f8','ecThAr.GAOES-RV.f8.center')

def need(path):
 if not path.exists(): raise FileNotFoundError(str(path))

workspace=Path(sys.argv[2]).expanduser().resolve()
if workspace.exists(): raise SystemExit('Workspace already exists; select a new path: '+str(workspace))
for name in FILES: need(REF/name)
for name in DB: need(REF/'database'/name)
for i in IDS+FLATS: need(DATA/('GRA'+i+'.fits'))
need(PKG/'gaoes.cl'); workspace.mkdir(parents=True);(workspace/'database').mkdir();(workspace/'uparm').mkdir()
for name in FILES: shutil.copy2(REF/name,workspace/name)
for name in DB: shutil.copy2(REF/'database'/name,workspace/'database'/name)
(workspace/'input_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
os.chdir(workspace)
os.environ['uparm']=str(workspace/'uparm')+'/'
print('WORKSPACE',workspace,flush=True)
from pyraf import iraf
iraf.set(uparm=str(workspace/'uparm')+'/')
iraf.noao(_doprint=0);iraf.imred(_doprint=0);iraf.echelle(_doprint=0);iraf.images(_doprint=0);iraf.imutil(_doprint=0);iraf.onedspec(_doprint=0)
iraf.set(gaoeshome=str(PKG)+'/')
iraf.clExecute('task $gaoes.pkg = "gaoeshome$gaoes.cl"')
iraf.gaoes()
iraf.apnorm1.unlearn()
for parameter in ('background','skybox','weights','pfit','clean','saturation','readnoise','gain','lsigma','usigma'):
 setattr(iraf.apnorm1,parameter,')apnormalize.'+parameter)
ref_com='ThAr.GAOES-RV.f8.center'; base='pilot_ref'
print('STAGE 0: build daily flat and recentered aperture',flush=True)
source_path=PKG/'gaoes_flat.cl'
source=source_path.read_text()
print('gaoes_flat.cl sha256:',hashlib.sha256(source_path.read_bytes()).hexdigest(),flush=True)
if not re.search(r'procedure\s+gaoes_flat\s*\(',source):
 raise RuntimeError('Unexpected gaoes_flat.cl procedure; inspect local script manually')
source=re.sub(r'procedure\s+gaoes_flat\s*\(', 'procedure gaoes_flat_auto(',source,count=1)
# Only modify the apall call which creates the nightly aperture; reject unexpected variants.
pattern=r'(apall\s*\(\s*apnew\b[\s\S]*?)(?=\n\s*apref\s*=\s*apnew)'
matches=list(re.finditer(pattern,source))
if len(matches)!=1 or len(re.findall(r'\brecent(?:er|e)-',matches[0].group(0)))!=1:
 raise RuntimeError('Cannot safely identify the aperture-creation recenter flag; inspect gaoes_flat.cl')
block=matches[0].group(0)
block2=re.sub(r'\brecent(?:er|e)-','recenter+',block,count=1)
source=source[:matches[0].start()]+block2+source[matches[0].end():]
local_task=workspace/'gaoes_flat_auto.cl';local_task.write_text(source)
(workspace/'flat_ids.txt').write_text(''.join(i+'\n' for i in FLATS))
iraf.task(gaoes_flat_auto=str(local_task))
iraf.gaoes_flat_auto(inlist='flat_ids.txt',indirec=str(DATA),outimg='FlatNight',ref_ap='Ap.GAOES-RV.f8',apflag='yes',new_ap='ApNight',st_x=-54,ed_x=53,scatter='yes',normalize='yes',interactive='no')
need(workspace/'ApNight.fits');need(workspace/'database'/'apApNight');need(workspace/'FlatNight.sc.nm.fits')
# The 20 overscan-corrected flats have already been combined; only delete
# the files this worker created in its isolated workspace, never raw GRA files.
for fid in FLATS:
 intermediate=workspace/('G'+fid+'o.fits')
 if intermediate.exists():intermediate.unlink()
print('Removed overscan-corrected flat intermediates after successful flat creation',flush=True)
ref_ap='ApNight';flat='FlatNight.sc.nm'
print('STAGE 1: prepare baseline',flush=True)
iraf.gaoes_overscan(inimage=str(DATA/('GRA'+IDS[0]+'.fits')),outimage=base)
need(workspace/(base+'.fits'))
iraf.apresize(ref_ap,refer='',llimit=0,ulimit=1,ylevel='INDEF',resize='yes',interactive='no')
iraf.apall(input=base,reference=ref_ap,output=base+'.center',interactive='no',resize='no',recenter='no',trace='no',find='no',edit='no')
need(workspace/(base+'.center.fits'))
iraf.ecreidentify(images=base+'.center',reference=ref_com,shift=0.,cradius=5.,threshold=10.,refit='yes',database='database',logfiles='STDOUT,pilot_ecreidentify.log')
need(workspace/'database'/('ec'+base+'.center'))
print('STAGE 2: reduce targets using baseline only',flush=True)
for i in IDS:
 print('TARGET',i,flush=True)
 iraf.grql(i,indirec=str(DATA),batch='no',interactive='no',ref_ap=ref_ap,flatimg=flat,thar1d=base+'.center',thar2d=base,cosmicra='no',scatter='no',ecfw='yes',getcnt='no',mk1d='no',splot='no',clean='yes')
 need(workspace/('G'+i+'o_ecfw.fits'))
 intermediate=workspace/('G'+i+'o.fits')
 if intermediate.exists():intermediate.unlink()
print('PILOT FINISHED: inspect ecreidentify logs and output spectra; no scientific validation has been performed.',flush=True)
