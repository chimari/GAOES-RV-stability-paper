#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import argparse
from datetime import datetime, date
from typing import Dict, Tuple, List, Optional

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


ROIS: Dict[str, Tuple[int, int, int, int]] = {
    "ROI0": (100, 399, 200, 499),
    "ROI1": (1800, 2099, 400, 699),
    "ROI2": (100, 399, 3300, 3599),
    "ROI3": (1800, 2099, 3100, 3399),
    "ROI4": (700, 999, 1800, 2099),
    "ROI5": (1200, 1499, 1800, 2099),
}


def ensure_dir(p: str):
    os.makedirs(p, exist_ok=True)


def parse_ymd(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def mjd_to_datetime(mjd: float) -> datetime:
    base = datetime(1858, 11, 17, 0, 0, 0)
    return base + pd.to_timedelta(float(mjd), unit="D")


def monthstart_ticks_every_2months_dt(dt_min: datetime, dt_max: datetime) -> List[datetime]:
    start = datetime(dt_min.year, dt_min.month, 1)
    end = datetime(dt_max.year, dt_max.month, 1)
    ticks = []
    cur = start
    while cur <= end:
        ticks.append(cur)
        y = cur.year + (cur.month + 2 - 1) // 12
        m = (cur.month + 2 - 1) % 12 + 1
        cur = datetime(y, m, 1)
    return ticks


def pearson_corr(a: np.ndarray, b: np.ndarray) -> float:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 3:
        return np.nan
    aa = a[m] - np.mean(a[m])
    bb = b[m] - np.mean(b[m])
    denom = np.sqrt(np.sum(aa * aa) * np.sum(bb * bb))
    if denom <= 0:
        return np.nan
    return float(np.sum(aa * bb) / denom)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="CENTROID_out")
    ap.add_argument("--roi", required=True, help="ROI0..ROI5")
    ap.add_argument("--env", required=True, choices=["temp", "press", "hum", "ccd"],
                    help="temp=OUT-TEND, press=OUT-PEND, hum=OUT-HEND, ccd=CCD-TAV(ignore<=10K)")
    ap.add_argument("--date-from", default=None, help="YYYY-MM-DD")
    ap.add_argument("--date-to", default=None, help="YYYY-MM-DD")
    ap.add_argument("--mjd-from", type=float, default=None)
    ap.add_argument("--mjd-to", type=float, default=None)
    args = ap.parse_args()

    if args.roi not in ROIS:
        raise SystemExit("Unknown ROI")

    meas_dir = os.path.join(args.outdir, "measure", args.roi)
    plot_dir = os.path.join(args.outdir, "plots", args.roi)
    ensure_dir(plot_dir)

    csv_path = os.path.join(meas_dir, f"{args.roi}_centroid_dxdy_log.csv")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(csv_path)

    df = pd.read_csv(csv_path)
    df = df[df["flag"].isin(["ok", "first"])].copy()
    df = df[np.isfinite(df["dx_abs"]) & np.isfinite(df["dy_abs"])]

    # date filtering from "YYYY/MM/DD"
    if args.date_from or args.date_to:
        d = pd.to_datetime(df["date"].astype(str).str.replace("/", "-"), errors="coerce").dt.date
        df["_d"] = d
        if args.date_from:
            df = df[df["_d"] >= parse_ymd(args.date_from)]
        if args.date_to:
            df = df[df["_d"] <= parse_ymd(args.date_to)]

    # mjd filtering
    if args.mjd_from is not None:
        df = df[df["mjd"] >= args.mjd_from]
    if args.mjd_to is not None:
        df = df[df["mjd"] <= args.mjd_to]

    if df.empty:
        raise SystemExit("No data in selected range")

    # x axis as datetime (for "every ~5/10/15 days" automatic)
    df["t_dt"] = df["mjd"].apply(mjd_to_datetime)

    # env + colors to match script4
    if args.env == "temp":
        env_key = "OUT-TEND"
        env_label = "OUT-TEND (°C)"
        env_color = "hotpink"
        env = pd.to_numeric(df.get(env_key, np.nan), errors="coerce")
    elif args.env == "press":
        env_key = "OUT-PEND"
        env_label = "OUT-PEND (hPa)"
        env_color = "orange"
        env = pd.to_numeric(df.get(env_key, np.nan), errors="coerce")
    elif args.env == "hum":
        env_key = "OUT-HEND"
        env_label = "OUT-HEND (%)"
        env_color = "tab:blue"
        env = pd.to_numeric(df.get(env_key, np.nan), errors="coerce")
    else:
        env_key = "CCD-TAV"
        env_label = "CCD-TAV (K, <=10K ignored)"
        env_color = "tab:green"
        env = pd.to_numeric(df.get(env_key, np.nan), errors="coerce")
        env = env.where(env > 10.0, np.nan)

    dx = df["dx_abs"].to_numpy(dtype=np.float64)
    dy = df["dy_abs"].to_numpy(dtype=np.float64)
    ev = env.to_numpy(dtype=np.float64)

    r_dx = pearson_corr(dx, ev)
    r_dy = pearson_corr(dy, ev)

    fig, axes = plt.subplots(3, 1, figsize=(14, 10), sharex=True)
    ax1, ax2, ax3 = axes

    ax1.plot(df["t_dt"], dx, marker=".", linestyle="None")
    ax1.set_ylabel("dx_abs (pix)")
    ax1.grid(True, alpha=0.3)
    ax1.text(0.98, 0.92, f"corr(dx_abs, {env_key}) = {r_dx:.3f}" if np.isfinite(r_dx) else "corr = NaN",
             transform=ax1.transAxes, ha="right", va="top")

    ax2.plot(df["t_dt"], dy, marker=".", linestyle="None")
    ax2.set_ylabel("dy_abs (pix)")
    ax2.grid(True, alpha=0.3)
    ax2.text(0.98, 0.92, f"corr(dy_abs, {env_key}) = {r_dy:.3f}" if np.isfinite(r_dy) else "corr = NaN",
             transform=ax2.transAxes, ha="right", va="top")

    ax3.plot(df["t_dt"], env, marker=".", linestyle="None", color=env_color)
    ax3.set_ylabel(env_label)
    ax3.grid(True, alpha=0.3)
    ax3.set_xlabel("Date")

    # Auto date ticks (5/10/15 days etc automatically)
    locator = mdates.AutoDateLocator(minticks=6, maxticks=12)
    formatter = mdates.ConciseDateFormatter(locator)
    ax3.xaxis.set_major_locator(locator)
    ax3.xaxis.set_major_formatter(formatter)

    # top axis: 2-month month start (optional but useful)
    tmin = df["t_dt"].min()
    tmax = df["t_dt"].max()
    top = ax1.twiny()
    top.set_xlim(ax1.get_xlim())
    ticks = monthstart_ticks_every_2months_dt(tmin.to_pydatetime(), tmax.to_pydatetime())
    top.set_xticks(ticks)
    top.set_xticklabels([t.strftime("%Y-%m-%d") for t in ticks],
                        rotation=45, ha="left", fontsize=9)

    fig.suptitle(f"{args.roi}: dx_abs, dy_abs vs {env_key}", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.96])

    tag = args.env
    png = os.path.join(plot_dir, f"{args.roi}_dxdy_vs_{tag}.png")
    pdf = os.path.join(plot_dir, f"{args.roi}_dxdy_vs_{tag}.pdf")
    fig.savefig(png, dpi=150, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    plt.close(fig)

    print("[out]", png)
    print("[out]", pdf)
    print("[done]")


if __name__ == "__main__":
    main()
