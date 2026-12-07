"""Render the PASJ 1D figures into an output directory from the saved tables."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copytree, copyfile
from subprocess import run
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / 'GAOES_RV_PASJ_1D_Supplementary_Data.zip'
parser = ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
out = parser.parse_args().output.resolve()
out.mkdir(parents=True, exist_ok=True)
copytree(ROOT/'plots', out, dirs_exist_ok=True)
data = out/'data'
data.mkdir(exist_ok=True)
(out/'figures').mkdir(exist_ok=True)
copyfile(out/'reference_line_local_dispersion.csv', data/'reference_line_local_dispersion.csv')
files = {
    'GAOES_604_pairs.csv': 'GAOES_604_pairs.csv',
    'diagnostics/aperture_frame_medians.csv': 'aperture_frame_medians.csv',
    'diagnostics/selected_gaussian_fits.csv': 'selected_gaussian_fits.csv',
    'diagnostics/selected_line_centers.csv': 'selected_line_centers.csv',
    'diagnostics/pseudo_stellar_thar_results.csv': 'pseudo_stellar_thar_results.csv',
    'diagnostics/rms_summary.csv': 'bracket_rms_summary.csv',
    'roi_results/roi3_matched_projection_604.csv': 'roi3_residuals.csv',
}
with ZipFile(ARCHIVE) as z:
    for source, dest in files.items():
        (data/dest).write_bytes(z.read(source))
roi = data/'roi3_residuals.csv'
roi.write_text(roi.read_text().replace('residual_2d_dy_ms', 'residual_2d_roi3_approx_ms', 1))
for script in ('fig6.py','fig7.py','fig8_fit.py','fig9.py','fig10.py','fig12.py',
               'history/analyze_history.py','history/history_extra.py','history/plot.py'):
    run([sys.executable, str(out/script)], check=True)
