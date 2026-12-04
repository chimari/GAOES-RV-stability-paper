#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import argparse
from datetime import datetime
from typing import Dict, Tuple, List

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec


ROIS: Dict[str, Tuple[int, int, int, int]] = {
    "ROI0": (100, 399, 200, 499),
    "ROI1": (1800, 2099, 400, 699),
    "ROI2": (100, 399, 3300, 3599),
    "ROI3": (1800, 2099, 3100, 3399),
    "ROI4": (700, 999, 1800, 2099),
    "ROI5": (1200, 1499, 1800, 2099),
}

DET_W = 2200
DET_H = 4100


def ensure_dir(p: str):
    os.makedirs(p, exist_ok=True)


def mjd_to_datetime(mjd: float) -> datetime:
    base = datetime(1858, 11, 17, 0, 0, 0)
    return base + pd.to_timedelta(float(mjd), unit="D")


def datetime_to_mjd(dt: datetime) -> float:
    base = datetime(1858, 11, 17, 0, 0, 0)
    return (dt - base).total_seconds() / 86400.0


def monthstart_ticks_every_2months_mjd(mjd_min: float, mjd_max: float) -> List[float]:
    dt_min = mjd_to_datetime(mjd_min)
    dt_max = mjd_to_datetime(mjd_max)
    start = datetime(dt_min.year, dt_min.month, 1)
    end = datetime(dt_max.year, dt_max.month, 1)

    ticks = []
    cur = start
    while cur <= end:
        ticks.append(datetime_to_mjd(cur))
        y = cur.year + (cur.month + 2 - 1) // 12
        m = (cur.month + 2 - 1) % 12 + 1
        cur = datetime(y, m, 1)
    return ticks


def read_roi_csv(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df = df[df["flag"].isin(["ok", "first"])].copy()
    df = df[np.isfinite(df["dx_abs"]) & np.isfinite(df["dy_abs"])]
    return df


def draw_detector_roi_schematic(ax, roi_colors: Dict[str, str]):
    ax.set_aspect("equal")
    ax.set_xlim(0, DET_W)
    # Y inverted: top is 0
    ax.set_ylim(DET_H, 0)
    ax.set_xlabel("X")
    ax.set_ylabel("Y (top=0)")
    ax.set_title("Detector + ROIs", fontsize=10)

    ax.plot([0, DET_W, DET_W, 0, 0], [0, 0, DET_H, DET_H, 0], linewidth=1.5)

    for roi, (x0, x1, y0, y1) in ROIS.items():
        c = roi_colors.get(roi, None)
        xs = [x0, x1, x1, x0, x0]
        ys = [y0, y0, y1, y1, y0]
        ax.plot(xs, ys, color=c, linewidth=2)
        ax.text(x0 + 10, y0 + 20, roi, color=c, fontsize=9)  # y0 is top edge now visually

    ax.grid(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="CENTROID_out")
    args = ap.parse_args()

    meas_dir = os.path.join(args.outdir, "measure")
    plot_dir = os.path.join(args.outdir, "plots")
    ensure_dir(plot_dir)

    roi_names = list(ROIS.keys())

    dfs = {}
    for roi in roi_names:
        csv_path = os.path.join(meas_dir, roi, f"{roi}_centroid_dxdy_log.csv")
        if not os.path.exists(csv_path):
            raise FileNotFoundError(csv_path)
        dfs[roi] = read_roi_csv(csv_path)

    mjd_min = min(df["mjd"].min() for df in dfs.values())
    mjd_max = max(df["mjd"].max() for df in dfs.values())

    cmap = plt.get_cmap("tab10")
    roi_colors = {roi: cmap(i % 10) for i, roi in enumerate(roi_names)}

    # 4 rows x 2 cols, right col for schematic at row 1-2 area
    fig = plt.figure(figsize=(16, 13))
    gs = GridSpec(4, 2, figure=fig, width_ratios=[4.8, 1.4], wspace=0.15, hspace=0.10)

    ax_dx = fig.add_subplot(gs[0, 0])
    ax_dy = fig.add_subplot(gs[1, 0], sharex=ax_dx)
    ax_t  = fig.add_subplot(gs[2, 0], sharex=ax_dx)
    ax_p  = fig.add_subplot(gs[3, 0], sharex=ax_dx)

    ax_schem = fig.add_subplot(gs[1:3, 1])  # ~2 panels height
    ax_blank0 = fig.add_subplot(gs[0, 1]); ax_blank0.axis("off")
    ax_blank3 = fig.add_subplot(gs[3, 1]); ax_blank3.axis("off")

    # dx_abs
    for roi, df in dfs.items():
        ax_dx.plot(df["mjd"], df["dx_abs"], marker=".", linestyle="None",
                   color=roi_colors[roi], label=roi)
    ax_dx.set_ylabel("dx_abs (pix)")
    ax_dx.grid(True, alpha=0.3)
    ax_dx.legend(loc="upper left", ncol=6, fontsize=9)

    # dy_abs
    for roi, df in dfs.items():
        ax_dy.plot(df["mjd"], df["dy_abs"], marker=".", linestyle="None",
                   color=roi_colors[roi])
    ax_dy.set_ylabel("dy_abs (pix)")
    ax_dy.grid(True, alpha=0.3)

    # env from ROI0 as representative
    df0 = dfs[roi_names[0]].copy()
    temp = pd.to_numeric(df0.get("OUT-TEND", np.nan), errors="coerce")
    pres = pd.to_numeric(df0.get("OUT-PEND", np.nan), errors="coerce")

    # Temperature (pink)
    ax_t.plot(df0["mjd"], temp, marker=".", linestyle="None",
              color="hotpink", label="OUT-TEND (°C)")
    ax_t.set_ylabel("Temp (°C)")
    ax_t.grid(True, alpha=0.3)

    # Pressure (orange-ish, not inverted)
    ax_p.plot(df0["mjd"], pres, marker=".", linestyle="None",
              color="orange", label="OUT-PEND (hPa)")
    ax_p.set_ylabel("Pressure (hPa)")
    ax_p.grid(True, alpha=0.3)

    ax_p.set_xlabel("MJD")

    # top axis (2-month month start)
    top = ax_dx.twiny()
    top.set_xlim(ax_dx.get_xlim())
    ticks = monthstart_ticks_every_2months_mjd(mjd_min, mjd_max)
    top.set_xticks(ticks)
    top.set_xticklabels([mjd_to_datetime(t).strftime("%Y-%m-%d") for t in ticks],
                        rotation=45, ha="left", fontsize=9)

    draw_detector_roi_schematic(ax_schem, roi_colors)

    fig.suptitle("All ROI: dx_abs, dy_abs, Temperature, Pressure", y=0.98)

    png = os.path.join(plot_dir, "CENTROID_allROI_dxdy_temp_pressure_4panel.png")
    pdf = os.path.join(plot_dir, "CENTROID_allROI_dxdy_temp_pressure_4panel.pdf")
    fig.savefig(png, dpi=150, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    plt.close(fig)

    print("[out]", png)
    print("[out]", pdf)
    print("[done]")


if __name__ == "__main__":
    main()
