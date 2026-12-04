#!/usr/bin/env python3
"""Filippenko 1982 eqs 1-2: dry-air estimate. Inputs vacuum wavelength Angstrom, pressure hPa, temperature C."""
import numpy as np
C=299792458.0

def refractive_index_dry(wavelength_vac_A,pressure_hPa,temperature_C):
 lam=np.asarray(wavelength_vac_A,dtype=float)/1e4;sigma2=1/(lam*lam);p=np.asarray(pressure_hPa,dtype=float)*760/1013.25;t=np.asarray(temperature_C,dtype=float)
 std=(64.328+29498.1/(146-sigma2)+255.4/(41-sigma2))*1e-6
 return 1+std*p*(1+(1.049-0.0157*t)*1e-6*p)/(720.883*(1+0.003661*t))
def measured_velocity(wavelength_vac_A,p_ref,p_obj,temperature_C):
 n0=refractive_index_dry(wavelength_vac_A,p_ref,temperature_C);n1=refractive_index_dry(wavelength_vac_A,p_obj,temperature_C)
 return C*(n0/n1-1)
if __name__=='__main__':
 for t in (19,20,21):
  print('T=',t,'C, 5500 A dry-air prediction for +1 hPa [m/s]:',float(measured_velocity(5500,977,978,t)))

def saturation_vapor_pressure_hPa(temperature_C):
    """Updated Buck expression (1996), liquid water; suitable near 19-21 C."""
    t=np.asarray(temperature_C,float)
    return 6.1121*np.exp((18.678-t/234.5)*t/(257.14+t))

def refractive_index_humid(wavelength_vac_A,pressure_hPa,temperature_C,rh_fraction):
    """Filippenko 1982 eqs 1-3; RH fraction at given T, saturation pressure hPa."""
    lam=np.asarray(wavelength_vac_A,float)/1e4;t=np.asarray(temperature_C,float)
    f=np.asarray(rh_fraction,float)*saturation_vapor_pressure_hPa(t)*760/1013.25
    reduction=(.0624-.000680/lam**2)/(1+.003661*t)*f*1e-6
    return refractive_index_dry(wavelength_vac_A,pressure_hPa,t)-reduction

def humid_velocity(wavelength_vac_A,p_ref,p_obj,temperature_C,rh_ref,rh_obj):
    n0=refractive_index_humid(wavelength_vac_A,p_ref,temperature_C,rh_ref)
    n1=refractive_index_humid(wavelength_vac_A,p_obj,temperature_C,rh_obj)
    return C*(n0/n1-1)
