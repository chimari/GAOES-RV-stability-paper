#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def ensure_outdir(p):
    os.makedirs(p, exist_ok=True)


def smooth_by_time_window(mjd, x, half_window_days=3.5):
    """
    mjd: 1D array (sorted)
    x  : 1D array
    half_window_days: 半窓 (±days)
    return: x_smooth (same length)
    """
    mjd = np.asarray(mjd, float)
    x = np.asarray(x, float)

    out = np.full_like(x, np.nan, dtype=float)
    n = len(x)

    for i in range(n):
        if not np.isfinite(x[i]) or not np.isfinite(mjd[i]):
            continue
        t0 = mjd[i] - half_window_days
        t1 = mjd[i] + half_window_days
        m = (mjd >= t0) & (mjd <= t1) & np.isfinite(x)
        if m.sum() < 2:
            out[i] = x[i]
        else:
            out[i] = np.nanmean(x[m])
    return out


def fit_for_delay(df, ycol="dy_abs", delay_days=30.0, smooth_days=7.0):
    """
    dy(t) ≈ a*P(t) + b*T_smooth(t-delay) + c
    smooth_days: 温度平滑化の窓幅（日）。例: 7日
    """
    for c in ["mjd", ycol, "OUT-TEND", "OUT-PEND"]:
        if c not in df.columns:
            raise ValueError(f"missing column: {c}")

    mjd = pd.to_numeric(df["mjd"], errors="coerce").to_numpy(float)
    y = pd.to_numeric(df[ycol], errors="coerce").to_numpy(float)
    T = pd.to_numeric(df["OUT-TEND"], errors="coerce").to_numpy(float)
    P = pd.to_numeric(df["OUT-PEND"], errors="coerce").to_numpy(float)

    m0 = np.isfinite(mjd) & np.isfinite(y) & np.isfinite(T) & np.isfinite(P)
    mjd, y, T, P = mjd[m0], y[m0], T[m0], P[m0]

    # 念のためMJDでソート（補間と平滑化のため）
    idx = np.argsort(mjd)
    mjd, y, T, P = mjd[idx], y[idx], T[idx], P[idx]

    # 温度を時間窓で平滑化（1週間幅）
    half = smooth_days / 2.0
    T_s = smooth_by_time_window(mjd, T, half_window_days=half)

    # 温度を遅れシフト：T_s_delayed(t) = T_s(t-delay)
    mjd_shift = mjd - delay_days
    T_del = np.interp(mjd_shift, mjd, T_s, left=np.nan, right=np.nan)

    m = np.isfinite(y) & np.isfinite(P) & np.isfinite(T_del)
    if m.sum() < 10:
        return None

    y2 = y[m]
    P2 = P[m]
    Td2 = T_del[m]

    X = np.column_stack([P2, Td2, np.ones_like(P2)])
    coef, *_ = np.linalg.lstsq(X, y2, rcond=None)
    a, b, c0 = coef

    yhat = X @ coef
    resid = y2 - yhat
    rmse = float(np.sqrt(np.mean(resid**2)))
    corr = float(np.corrcoef(y2, yhat)[0, 1]) if len(y2) > 2 else np.nan

    ss_res = float(np.sum((y2 - yhat) ** 2))
    ss_tot = float(np.sum((y2 - np.mean(y2)) ** 2))
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else np.nan

    return {
        "delay_days": float(delay_days),
        "smooth_days": float(smooth_days),
        "aP": float(a),
        "bTdelay": float(b),
        "c": float(c0),
        "rmse": rmse,
        "corr": corr,
        "r2": r2,
        "n": int(m.sum()),
    }


def choose_best_delay(df, ycol="dy_abs", delay_min=0, delay_max=60, delay_step=1, smooth_days=7.0):
    best = None
    rows = []
    for d in np.arange(delay_min, delay_max + 1e-9, delay_step):
        res = fit_for_delay(df, ycol=ycol, delay_days=float(d), smooth_days=smooth_days)
        if res is None:
            continue
        rows.append(res)
        if (best is None) or (res["rmse"] < best["rmse"]):
            best = res
    return best, pd.DataFrame(rows)


def apply_best_model(df, best, ycol="dy_abs"):
    mjd = pd.to_numeric(df["mjd"], errors="coerce").to_numpy(float)
    y = pd.to_numeric(df[ycol], errors="coerce").to_numpy(float)
    T = pd.to_numeric(df["OUT-TEND"], errors="coerce").to_numpy(float)
    P = pd.to_numeric(df["OUT-PEND"], errors="coerce").to_numpy(float)

    m0 = np.isfinite(mjd) & np.isfinite(T) & np.isfinite(P)
    mjd0, T0, P0 = mjd[m0], T[m0], P[m0]

    # sort for smoothing/interp
    idx = np.argsort(mjd0)
    mjd0, T0, P0 = mjd0[idx], T0[idx], P0[idx]

    # smooth temperature
    half = best["smooth_days"] / 2.0
    T0_s = smooth_by_time_window(mjd0, T0, half_window_days=half)

    # delayed temperature at original df mjd
    T_del = np.full(len(df), np.nan, float)
    mjd_all = pd.to_numeric(df["mjd"], errors="coerce").to_numpy(float)
    m_all = np.isfinite(mjd_all)
    T_del[m_all] = np.interp(mjd_all[m_all] - best["delay_days"], mjd0, T0_s,
                             left=np.nan, right=np.nan)

    y_pred = best["aP"] * P + best["bTdelay"] * T_del + best["c"]

    out = df.copy()
    out["T_smooth_days"] = best["smooth_days"]
    out["T_delay_days"] = best["delay_days"]
    out["T_delayed_smooth"] = T_del
    out[f"{ycol}_pred"] = y_pred
    out[f"{ycol}_resid"] = pd.to_numeric(out[ycol], errors="coerce") - out[f"{ycol}_pred"]
    return out


def plot_delay_scan(df_scan, out_png):
    fig = plt.figure(figsize=(10, 5))
    ax = plt.gca()
    ax.plot(df_scan["delay_days"], df_scan["rmse"], "-o", ms=3)
    ax.set_xlabel("Temperature delay Δt (days)")
    ax.set_ylabel("RMSE")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


def plot_timeseries(df2, roi, ycol, best, out_png, out_pdf):
    mjd = pd.to_numeric(df2["mjd"], errors="coerce").to_numpy(float)
    y = pd.to_numeric(df2[ycol], errors="coerce").to_numpy(float)
    ypred = pd.to_numeric(df2[f"{ycol}_pred"], errors="coerce").to_numpy(float)
    T = pd.to_numeric(df2["OUT-TEND"], errors="coerce").to_numpy(float)
    P = pd.to_numeric(df2["OUT-PEND"], errors="coerce").to_numpy(float)
    Td = pd.to_numeric(df2["T_delayed_smooth"], errors="coerce").to_numpy(float)

    fig, axes = plt.subplots(4, 1, figsize=(14, 12), sharex=True)
    ax0, ax1, ax2, ax3 = axes

    ax0.plot(mjd, y, ".", ms=3, label=f"{ycol} obs")
    ax0.plot(mjd, ypred, ".", ms=3, label=f"{ycol} pred")
    ax0.set_ylabel(ycol)
    ax0.grid(True, alpha=0.3)
    ax0.legend(loc="best")

    txt = (f"ROI={roi}  model: {ycol}(t) ≈ a*P(t) + b*T_smooth(t-Δt) + c\n"
           f"T smooth={best['smooth_days']:.1f} d   Δt={best['delay_days']:.1f} d\n"
           f"a={best['aP']:.6g}  b={best['bTdelay']:.6g}  c={best['c']:.6g}\n"
           f"N={best['n']}  RMSE={best['rmse']:.4g}  corr={best['corr']:.4g}  R²={best['r2']:.4g}")
    ax0.text(0.01, 0.02, txt, transform=ax0.transAxes, fontsize=10,
             va="bottom", ha="left",
             bbox=dict(facecolor="white", alpha=0.7, edgecolor="none"))

    ax1.plot(mjd, P, ".", ms=3, color="orange")
    ax1.set_ylabel("OUT-PEND (hPa)")
    ax1.grid(True, alpha=0.3)

    ax2.plot(mjd, T, ".", ms=3, color="hotpink")
    ax2.set_ylabel("OUT-TEND raw (°C)")
    ax2.grid(True, alpha=0.3)

    ax3.plot(mjd, Td, ".", ms=3, color="hotpink")
    ax3.set_ylabel("T_smooth(t-Δt) (°C)")
    ax3.set_xlabel("MJD")
    ax3.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    fig.savefig(out_pdf)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--ycol", default="dy_abs")
    ap.add_argument("--roi", default=None)
    ap.add_argument("--outdir", default="CENTROID_out_fit_delay")
    ap.add_argument("--delay-min", type=float, default=0.0)
    ap.add_argument("--delay-max", type=float, default=60.0)
    ap.add_argument("--delay-step", type=float, default=1.0)
    ap.add_argument("--smooth-days", type=float, default=7.0)
    args = ap.parse_args()

    ensure_outdir(args.outdir)
    df = pd.read_csv(args.csv)

    roi = args.roi
    if roi is None:
        roi = os.path.basename(args.csv).split("_")[0]
    print(f"[info] ROI={roi}")

    best, df_scan = choose_best_delay(df, ycol=args.ycol,
                                      delay_min=args.delay_min,
                                      delay_max=args.delay_max,
                                      delay_step=args.delay_step,
                                      smooth_days=args.smooth_days)
    if best is None:
        raise SystemExit("No valid delay could be fitted (too few valid points).")

    print("\n=== Best delay fit ===")
    for k in ["smooth_days", "delay_days", "aP", "bTdelay", "c", "n", "rmse", "corr", "r2"]:
        print(f"{k}: {best[k]}")

    scan_csv = os.path.join(args.outdir, f"{roi}_{args.ycol}_delay_scan_smoothT.csv")
    df_scan.to_csv(scan_csv, index=False)
    print(f"[out] {scan_csv}")

    scan_png = os.path.join(args.outdir, f"{roi}_{args.ycol}_delay_scan_smoothT.png")
    plot_delay_scan(df_scan, scan_png)
    print(f"[out] {scan_png}")

    df2 = apply_best_model(df, best, ycol=args.ycol)
    out_csv = os.path.join(args.outdir, f"{roi}_{args.ycol}_fit_TP_delay_smoothT.csv")
    df2.to_csv(out_csv, index=False)
    print(f"[out] {out_csv}")

    out_png = os.path.join(args.outdir, f"{roi}_{args.ycol}_fit_TP_delay_smoothT_timeseries.png")
    out_pdf = os.path.join(args.outdir, f"{roi}_{args.ycol}_fit_TP_delay_smoothT_timeseries.pdf")
    plot_timeseries(df2, roi, args.ycol, best, out_png, out_pdf)
    print(f"[out] {out_png}")
    print(f"[out] {out_pdf}")


if __name__ == "__main__":
    main()
