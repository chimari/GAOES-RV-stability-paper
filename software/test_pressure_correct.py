#!/usr/bin/env python3
"""Integration tests on synthetic FITS, no observatory data required."""
import subprocess,sys,tempfile,unittest
from pathlib import Path
import numpy as np
from astropy.io import fits
P=Path(__file__).resolve().parent/'gaoes_pressure_correct.py'
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/'20260209').mkdir();self.s=self.root/'star.fits';self.r=self.root/'20260209/GRA00028089.fits';self.o=self.root/'star_pcorr.fits'
  h=fits.Header();h['INSTRUME']='GAOES-RV';h['DATA-TYP']='OBJECT';h['G_THAR2D']='ThAr.00028089';h['G_THAR1D']='ThAr.00028089.center';h['OUT-PSTR']=980.4;h['OUT-PEND']=980.6;h['CTYPE1']='LINEAR';h['DC-FLAG']=0;h['WAT0_001']='system=equispec';h['WAT1_001']='wtype=linear label=Wavelength units=Angstroms';h['CRVAL1']=5144.6;h['CRPIX1']=1.0;h['CDELT1']=.02;h['CD1_1']=.02
  fits.PrimaryHDU(np.arange(40000,dtype='f4'),header=h).writeto(self.s)
  h=fits.Header();h['DATA-TYP']='COMPARISON';h['OBJECT']='ThAr';h['FRAMEID']='GRA00028089';h['EXP-ID']='GRA00028089';h['OUT-PSTR']=979.5;h['OUT-PEND']=979.5;fits.PrimaryHDU(np.zeros((2,2),dtype='i2'),header=h).writeto(self.r)
 def tearDown(self):self.tmp.cleanup()
 def call(self,*a):return subprocess.run([sys.executable,str(P),str(self.s),'--data-root',str(self.root),'--confirm-topocentric-air',*map(str,a)],capture_output=True,text=True)
 def test_positive_pressure_and_flux(self):
  r=self.call();self.assertEqual(r.returncode,0,r.stderr);src=fits.open(self.s);out=fits.open(self.o)
  try:
   np.testing.assert_array_equal(src[0].data,out[0].data);h=out[0].header
   self.assertEqual(h['GAPREF'],'GRA00028089');self.assertAlmostEqual(h['GAPDELP'],1.0);self.assertLess(h['GAPDV'],0);self.assertGreater(h['GAPSCALE'],1);self.assertGreater(h['CRVAL1'],src[0].header['CRVAL1']);self.assertGreater(h['CD1_1'],src[0].header['CD1_1']);self.assertEqual(h['CD1_1'],h['CDELT1']);self.assertLess(h['GAPERR'],1);self.assertTrue(out[0].verify_checksum())
  finally:src.close();out.close()
  r=self.call();self.assertNotEqual(r.returncode,0)
 def test_method_selection_and_recorded_predictions(self):
  r=self.call('--method','empirical','--empirical-coefficient','-89.0');self.assertEqual(r.returncode,0,r.stderr)
  h=fits.getheader(self.o);self.assertEqual(h['GAPCORR'],'EMPIRIC');self.assertAlmostEqual(h['GAPEMDV'],-89.0);self.assertAlmostEqual(h['GAPDV'],-89.0);self.assertAlmostEqual(h['GAPCOEF'],-89.0);self.assertLess(h['GAPTHDV'],0);self.assertNotAlmostEqual(h['GAPTHDV'],h['GAPEMDV'],places=1);self.assertAlmostEqual(h['GAPERR'],0.0,places=5)
  self.assertIn('Theory apparent velocity',r.stdout);self.assertIn('Empirical apparent velocity',r.stdout)
  self.o.unlink();r=self.call('--method','theory');self.assertEqual(r.returncode,0,r.stderr);h=fits.getheader(self.o);self.assertEqual(h['GAPCORR'],'FILIP82');self.assertAlmostEqual(h['GAPDV'],h['GAPTHDV']);self.assertAlmostEqual(h['GAPEMDV'],-89.0)
  self.o.unlink();r=self.call('--empirical-coefficient','nan');self.assertNotEqual(r.returncode,0);self.assertFalse(self.o.exists())
 def test_negative_and_zero(self):
  with fits.open(self.r,mode='update') as h:h[0].header['OUT-PSTR']=981.5;h[0].header['OUT-PEND']=981.5
  r=self.call();self.assertEqual(r.returncode,0,r.stderr);h=fits.getheader(self.o);self.assertGreater(h['GAPDV'],0);self.assertLess(h['GAPSCALE'],1)
  self.o.unlink()
  with fits.open(self.r,mode='update') as h:h[0].header['OUT-PSTR']=980.5;h[0].header['OUT-PEND']=980.5
  r=self.call();self.assertEqual(r.returncode,0,r.stderr);h=fits.getheader(self.o);self.assertAlmostEqual(h['GAPSCALE'],1.0,places=14)
 def test_missing_pressure_and_wrong_ref(self):
  with fits.open(self.r,mode='update') as h:del h[0].header['OUT-PEND']
  r=self.call();self.assertNotEqual(r.returncode,0);self.assertFalse(self.o.exists());self.assertIn('OUT-PEND',r.stderr)
  with fits.open(self.r,mode='update') as h:h[0].header['OUT-PEND']=980.0;h[0].header['FRAMEID']='GRA00000001'
  r=self.call();self.assertNotEqual(r.returncode,0);self.assertFalse(self.o.exists())
 def test_double_correction_and_bad_wcs(self):
  r=self.call();self.assertEqual(r.returncode,0,r.stderr)
  out2=self.root/'twice.fits';r=subprocess.run([sys.executable,str(P),str(self.o),'--thar',str(self.r),'--confirm-topocentric-air','--output',str(out2)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertFalse(out2.exists())
  self.o.unlink()
  with fits.open(self.s,mode='update') as h:h[0].header['DC-FLAG']=1
  r=self.call();self.assertNotEqual(r.returncode,0);self.assertFalse(self.o.exists())
 def test_dry_run(self):
  r=self.call('--dry-run');self.assertEqual(r.returncode,0,r.stderr);self.assertFalse(self.o.exists())
if __name__=='__main__':unittest.main()
