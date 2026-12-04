#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import glob
import csv
import argparse
from dataclasses import dataclass
from datetime import datetime, date
from typing import Dict, Tuple, List, Optional

import numpy as np
from astropy.io import fits
from scipy.ndimage import gaussian_filter, label as nd_label


# -----------------------------
# ROI definitions (UPDATED)
# -----------------------------
ROIS: Dict[str, Tuple[int, int, int, int]] = {
    "ROI0": (100, 399, 200, 499),
    "ROI1": (1800, 2099, 400, 699),
    "ROI2": (100, 399, 3300, 3599),
    "ROI3": (1800, 2099, 3100, 3399),
    "ROI4": (700, 999, 1800, 2099),
    "ROI5": (1200, 1499, 1800, 2099),
}

MIN_DATE_DEFAULT = date(2023, 8, 1)


@dataclass
class FrameRec:
    path: str
    mjd: float
    date_str: str
    date_obj: date
    out_tend: float
    out_pend: float
    out_hend: float
    ccd_tav: float


# -----------------------------
# helpers
# -----------------------------
def ensure_dir(p: str):
    os.makedirs(p, exist_ok=True)


def parse_ymd(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def get_float(hdr, key: str, default=np.nan) -> float:
    try:
        if key in hdr and hdr[key] is not None:
            return float(hdr[key])
    except Exception:
        return float(default)
    return float(default)


def parse_date_from_header(hdr) -> Tuple[Optional[date], str]:
    for key in ("OBS-DATE", "DATE-OBS", "DATE"):
        if key in hdr and hdr[key]:
            s = str(hdr[key]).strip()
            m = re.match(r"^(\d{4})[-/](\d{2})[-/](\d{2})", s)
            if m:
                y, mo, d = map(int, m.groups())
                try:
                    dobj = date(y, mo, d)
                    return dobj, f"{y:04d}/{mo:02d}/{d:02d}"
                except Exception:
                    pass
    return None, "----/--/--"


def is_candidate_path(p: str) -> bool:
    return bool(re.search(r"/\d{8}/GRA[^/]*\.fits$", p, re.IGNORECASE))


def scan_fits_list(pattern: str) -> List[str]:
    paths = glob.glob(pattern)
    paths = [p for p in paths if is_candidate_path(p)]
    return sorted(paths)


def crop_roi(img: np.ndarray, roi: Tuple[int, int, int, int]) -> np.ndarray:
    x0, x1, y0, y1 = roi
    return img[y0:y1 + 1, x0:x1 + 1]


def mad(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=np.float64)
    med = np.nanmedian(x)
    return float(np.nanmedian(np.abs(x - med))) * 1.4826


# -----------------------------
# centroid detection (winsorized)
# -----------------------------
def detect_blobs_centroids(
    img: np.ndarray,
    smooth_sigma: float = 1.0,
    k_mad: float = 8.0,
    area_min: int = 8,
    area_max: int = 5000,
    bbox_w_min: int = 3,
    bbox_w_max: int = 220,
    bbox_h_min: int = 2,
    bbox_h_max: int = 140,
    winsor_pctl: float = 99.0,
):
    a = img.astype(np.float64)

    bg = np.nanmedian(a)
    pos = a - bg
    pos[pos < 0] = 0.0

    sm = gaussian_filter(pos, smooth_sigma)

    m = np.nanmedian(sm)
    s = mad(sm)
    if not np.isfinite(s) or s <= 1e-12:
        s = float(np.nanstd(sm) + 1e-12)

    thr = m + k_mad * s
    mask = sm > thr

    lab, nlab = nd_label(mask)
    centroids = []
    if nlab == 0:
        return centroids

    for lab_id in range(1, nlab + 1):
        ys, xs = np.where(lab == lab_id)
        area = int(xs.size)
        if area < area_min or area > area_max:
            continue

        x_min = int(xs.min()); x_max = int(xs.max())
        y_min = int(ys.min()); y_max = int(ys.max())
        bw = x_max - x_min + 1
        bh = y_max - y_min + 1
        if not (bbox_w_min <= bw <= bbox_w_max and bbox_h_min <= bh <= bbox_h_max):
            continue

        vals = pos[ys, xs].astype(np.float64)
        if winsor_pctl is not None and 0.0 < winsor_pctl < 100.0:
            cap = float(np.nanpercentile(vals, winsor_pctl))
            if np.isfinite(cap) and cap > 0:
                vals = np.minimum(vals, cap)

        wsum = float(vals.sum())
        if not np.isfinite(wsum) or wsum <= 0:
            continue

        xc = float((xs * vals).sum() / wsum)
        yc = float((ys * vals).sum() / wsum)
        centroids.append((xc, yc, wsum))

    centroids.sort(key=lambda t: t[2], reverse=True)
    return centroids


# -----------------------------
# matching + robust shift
# -----------------------------
def match_points_nearest(prev_xy: np.ndarray, cur_xy: np.ndarray, max_shift: float):
    pairs = []
    if prev_xy.size == 0 or cur_xy.size == 0:
        return pairs

    used_cur = set()
    for i, (px, py) in enumerate(prev_xy):
        dx_all = cur_xy[:, 0] - px
        dy_all = cur_xy[:, 1] - py
        dist2 = dx_all * dx_all + dy_all * dy_all
        j = int(np.argmin(dist2))
        dist = float(np.sqrt(dist2[j]))
        if dist <= max_shift and j not in used_cur:
            used_cur.add(j)
            pairs.append((i, j, float(dx_all[j]), float(dy_all[j]), dist))
    return pairs


def robust_shift_from_pairs(pairs, min_pairs: int, outlier_k: float):
    if len(pairs) < min_pairs:
        return np.nan, np.nan, 0

    dxs = np.array([p[2] for p in pairs], dtype=np.float64)
    dys = np.array([p[3] for p in pairs], dtype=np.float64)

    mdx = float(np.median(dxs))
    mdy = float(np.median(dys))

    sx = mad(dxs); sy = mad(dys)
    if not np.isfinite(sx) or sx < 1e-6:
        sx = float(np.std(dxs) + 1e-6)
    if not np.isfinite(sy) or sy < 1e-6:
        sy = float(np.std(dys) + 1e-6)

    keep = (np.abs(dxs - mdx) <= outlier_k * sx) & (np.abs(dys - mdy) <= outlier_k * sy)
    if int(keep.sum()) < min_pairs:
        return np.nan, np.nan, int(keep.sum())

    dx2 = dxs[keep]
    dy2 = dys[keep]
    return float(np.median(dx2)), float(np.median(dy2)), int(dx2.size)


# -----------------------------
# main
# -----------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="/data1/????????/GRA????????.fits")
    ap.add_argument("--outdir", default="CENTROID_out")
    ap.add_argument("--date-from", default="2023-08-01")
    ap.add_argument("--date-to", default=None, help="YYYY-MM-DD (optional)")
    ap.add_argument("--smooth", type=float, default=1.0)
    ap.add_argument("--k-mad", type=float, default=8.0)
    ap.add_argument("--winsor", type=float, default=99.0)
    ap.add_argument("--max-shift", type=float, default=5.0)
    ap.add_argument("--min-pairs", type=int, default=10)
    ap.add_argument("--outlier-k", type=float, default=3.5)
    ap.add_argument("--progress", type=int, default=500)
    args = ap.parse_args()

    outdir = args.outdir
    if os.path.exists(os.path.join(outdir, "env", "env_master.csv")):
        raise SystemExit("Output already exists; choose a new --outdir to avoid overwriting.")
    ensure_dir(outdir)

    date_from = parse_ymd(args.date_from) if args.date_from else MIN_DATE_DEFAULT
    date_to = parse_ymd(args.date_to) if args.date_to else date(2100, 1, 1)

    # output layout
    meas_dir = os.path.join(outdir, "measure")
    env_dir = os.path.join(outdir, "env")
    ensure_dir(meas_dir)
    ensure_dir(env_dir)
    for nm in ROIS.keys():
        ensure_dir(os.path.join(meas_dir, nm))

    env_csv = os.path.join(env_dir, "env_master.csv")

    print("=== [1/3] Scan FITS list ===")
    paths = scan_fits_list(args.glob)
    print(f"[scan] candidates: {len(paths)}")

    print("=== [2/3] Build COMPARISON frame list ===")
    frames: List[FrameRec] = []
    n = len(paths)
    scan_errors = []
    for i, p in enumerate(paths):
        if i % max(1, args.progress) == 0 and i > 0:
            print(f"[scan] {i}/{n}")
        try:
            hdr = fits.getheader(p, ext=0, memmap=False)
            if str(hdr.get("DATA-TYP", "")).strip().upper() != "COMPARISON":
                continue

            dobj, dstr = parse_date_from_header(hdr)
            if dobj is None:
                continue
            if dobj < date_from or dobj > date_to:
                continue

            mjd = get_float(hdr, "MJD", default=np.nan)
            if not np.isfinite(mjd):
                mjd = get_float(hdr, "MJD-OBS", default=np.nan)

            if not np.isfinite(mjd):
                scan_errors.append((p, "missing MJD and MJD-OBS"))
                continue
            frames.append(FrameRec(
                path=p,
                mjd=float(mjd),
                date_str=dstr,
                date_obj=dobj,
                out_tend=get_float(hdr, "OUT-TEND", default=np.nan),
                out_pend=get_float(hdr, "OUT-PEND", default=np.nan),
                out_hend=get_float(hdr, "OUT-HEND", default=np.nan),
                ccd_tav=get_float(hdr, "CCD-TAV", default=np.nan),
            ))
        except Exception as exc:
            scan_errors.append((p, repr(exc)))
            continue

    with open(os.path.join(outdir, "scan_errors.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "error"])
        writer.writerows(scan_errors)
    print(f"[scan] header errors or missing MJD: {len(scan_errors)}")
    frames.sort(key=lambda r: (np.nan_to_num(r.mjd, nan=1e18), r.date_str, r.path))
    print(f"[scan] frames: {len(frames)}")
    if not frames:
        raise SystemExit("[error] no COMPARISON frames found")

    # write env master
    with open(env_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seq", "mjd", "date", "path", "OUT-TEND", "OUT-PEND", "OUT-HEND", "CCD-TAV"])
        for seq, rec in enumerate(frames):
            w.writerow([seq, rec.mjd, rec.date_str, rec.path, rec.out_tend, rec.out_pend, rec.out_hend, rec.ccd_tav])

    # prepare per-ROI CSV writers
    roi_csv_paths = {}
    roi_writers = {}
    roi_files = {}
    for nm in ROIS.keys():
        p = os.path.join(meas_dir, nm, f"{nm}_centroid_dxdy_log.csv")
        roi_csv_paths[nm] = p
        f = open(p, "w", newline="", encoding="utf-8")
        roi_files[nm] = f
        w = csv.writer(f)
        roi_writers[nm] = w
        w.writerow([
            "seq", "mjd", "date", "path",
            "dx", "dy", "dx_abs", "dy_abs",
            "n_pairs", "n_prev", "n_cur", "flag",
            "OUT-TEND", "OUT-PEND", "OUT-HEND", "CCD-TAV"
        ])

    # per-ROI state
    state = {}
    for nm in ROIS.keys():
        state[nm] = dict(
            has_prev=False,
            prev_xy=None,
            dx_abs=0.0,
            dy_abs=0.0
        )

    print("=== [3/3] Measure centroid drift for ROI0-5 ===")
    for seq, rec in enumerate(frames):
        if seq % 200 == 0:
            print(f"[proc] {seq}/{len(frames)}  {rec.date_str}")

        # read FITS once per frame
        try:
            with fits.open(rec.path, memmap=False) as hdul:
                img = hdul[0].data
                if img is None:
                    continue
                img = np.asarray(img)
        except Exception as exc:
            raise RuntimeError(f"Could not read FITS image {rec.path}: {exc}") from exc
        if img.ndim != 2 or img.shape[0] < 3600 or img.shape[1] < 2100:
            raise RuntimeError(f"Unexpected image shape for {rec.path}: {img.shape}")

        for nm, roi in ROIS.items():
            st = state[nm]
            roi_img = crop_roi(img, roi).astype(np.float32)

            pts = detect_blobs_centroids(
                roi_img,
                smooth_sigma=args.smooth,
                k_mad=args.k_mad,
                winsor_pctl=args.winsor
            )
            cur_xy = np.array([(p[0], p[1]) for p in pts], dtype=np.float64)

            if not st["has_prev"]:
                st["has_prev"] = True
                st["prev_xy"] = cur_xy.copy()
                st["dx_abs"] = 0.0
                st["dy_abs"] = 0.0
                roi_writers[nm].writerow([
                    seq, rec.mjd, rec.date_str, rec.path,
                    0.0, 0.0, st["dx_abs"], st["dy_abs"],
                    0, 0, int(cur_xy.shape[0]), "first",
                    rec.out_tend, rec.out_pend, rec.out_hend, rec.ccd_tav
                ])
                continue

            pairs = match_points_nearest(st["prev_xy"], cur_xy, max_shift=args.max_shift)
            dx, dy, n_used = robust_shift_from_pairs(pairs, min_pairs=args.min_pairs, outlier_k=args.outlier_k)

            if not (np.isfinite(dx) and np.isfinite(dy)):
                # reject: keep prev reference, do not update cumulative
                roi_writers[nm].writerow([
                    seq, rec.mjd, rec.date_str, rec.path,
                    np.nan, np.nan, st["dx_abs"], st["dy_abs"],
                    n_used, int(st["prev_xy"].shape[0]) if st["prev_xy"] is not None else 0,
                    int(cur_xy.shape[0]), "reject",
                    rec.out_tend, rec.out_pend, rec.out_hend, rec.ccd_tav
                ])
                continue

            st["dx_abs"] += dx
            st["dy_abs"] += dy
            st["prev_xy"] = cur_xy.copy()

            roi_writers[nm].writerow([
                seq, rec.mjd, rec.date_str, rec.path,
                dx, dy, st["dx_abs"], st["dy_abs"],
                n_used, int(st["prev_xy"].shape[0]), int(cur_xy.shape[0]), "ok",
                rec.out_tend, rec.out_pend, rec.out_hend, rec.ccd_tav
            ])

    for f in roi_files.values():
        f.close()

    print("[out] env:", env_csv)
    for nm, p in roi_csv_paths.items():
        print("[out] roi:", p)
    print("[done]")


if __name__ == "__main__":
    main()
