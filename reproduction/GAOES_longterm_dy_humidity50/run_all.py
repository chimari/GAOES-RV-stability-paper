#!/usr/bin/env python3
from pathlib import Path
import subprocess,shutil,sys
p=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(p/'pressure_upstream/make_figure.py')],check=True)
for name in ('daily_pressure_theory_and_residual.csv','reference_summary.csv','roi3_reference_lines_and_dispersion.csv'):
 shutil.copy2(p/'pressure_upstream'/name,p/name)
subprocess.run([sys.executable,str(p/'analyze_setpoint_lags.py')],check=True)
subprocess.run([sys.executable,str(p/'plot_temperature_overview.py')],check=True)
