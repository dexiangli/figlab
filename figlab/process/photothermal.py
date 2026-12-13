# -*- coding: utf-8 -*-
"""Photothermal time-temperature and concentration/group response processors."""
from __future__ import annotations

import math
import statistics

from .base import SpectrumProcessor, register


def interpolate_temp(rows: list[dict], target_s: float) -> float:
    """Linearly interpolate temp_C at target_s along time-ordered rows."""
    pts = sorted(((float(r["time_s"]), float(r["temp_C"])) for r in rows),
                 key=lambda item: item[0])
    if not pts:
        raise ValueError("Empty photothermal rows")
    if target_s <= pts[0][0]:
        return pts[0][1]
    if target_s >= pts[-1][0]:
        return pts[-1][1]
    for (t0, y0), (t1, y1) in zip(pts, pts[1:]):
        if t0 <= target_s <= t1:
            if t1 == t0:
                return y0
            return y0 + (y1 - y0) * (target_s - t0) / (t1 - t0)
    return pts[-1][1]


def baseline_temp(rows: list[dict], window_s: tuple[float, float] = (0.0, 10.0)) -> float:
    """Return median temperature in the pre-irradiation baseline window."""
    lo, hi = float(window_s[0]), float(window_s[1])
    vals = [float(r["temp_C"]) for r in rows if lo <= float(r["time_s"]) <= hi]
    if not vals:
        ordered = sorted(rows, key=lambda r: float(r["time_s"]))
        vals = [float(ordered[0]["temp_C"])]
    return float(statistics.median(vals))


def centered_moving_average(points: list[tuple[float, float, dict]],
                            window_s: float) -> list[tuple[float, float, dict]]:
    """Centered time-window average for curve display only (never alters raw data)."""
    if window_s <= 0 or len(points) < 3:
        return points
    half = window_s / 2.0
    ts = [p[0] for p in points]
    ys = [p[1] for p in points]
    out = []
    left = 0
    right = 0
    n = len(points)
    running_sum = 0.0
    for i, t in enumerate(ts):
        while right < n and ts[right] <= t + half:
            running_sum += ys[right]
            right += 1
        while left < n and ts[left] < t - half:
            running_sum -= ys[left]
            left += 1
        count = max(right - left, 1)
        out.append((t, running_sum / count, points[i][2]))
    return out


@register
class PhotothermalProcessor(SpectrumProcessor):
    name = "photothermal"

    def geometry(self, rows: list[dict]) -> dict:
        ordered = sorted(rows, key=lambda r: float(r["time_s"]))
        t0 = baseline_temp(ordered, (0.0, 10.0))
        t5 = baseline_temp(ordered, (0.0, 5.0))
        t130 = interpolate_temp(ordered, 130.0)
        t150 = interpolate_temp(ordered, 150.0)
        temps = [float(r["temp_C"]) for r in ordered]
        return {
            "n_points": len(ordered),
            "t_first_s": float(ordered[0]["time_s"]),
            "t_last_s": float(ordered[-1]["time_s"]),
            "T_min_C": min(temps),
            "T_max_C": max(temps),
            "T_baseline_0_5s_C": round(t5, 4),
            "T_baseline_0_10s_C": round(t0, 4),
            "T_130s_C": round(t130, 4),
            "delta_T_130s_C": round(t130 - t0, 4),
            "T_150s_C": round(t150, 4),
            "delta_T_150s_C": round(t150 - t0, 4),
            "kind": "measured",
        }

    def truncate(self, rows: list[dict], geom: dict, tail) -> list[dict]:
        ordered = sorted(rows, key=lambda r: float(r["point_index"]))
        limit = float(tail or 0)
        if limit > 0:
            kept = [r for r in ordered if float(r["time_s"]) <= limit + 1e-9]
            if kept:
                return kept
        return ordered


@register
class PhotothermalResponseProcessor(SpectrumProcessor):
    name = "photothermal_response"

    def geometry(self, rows: list[dict]) -> dict:
        vals = []
        for col in ("delta_C", "temp_C"):
            vals = [float(r[col]) for r in rows if str(r.get(col, "")).strip() != ""]
            if vals:
                break
        return {
            "n_points": len(rows),
            "delta_min_C": min(vals) if vals else None,
            "delta_max_C": max(vals) if vals else None,
            "kind": "measured",
        }

    def truncate(self, rows: list[dict], geom: dict, tail) -> list[dict]:
        return sorted(rows, key=lambda r: float(r["point_index"]))

    def fit(self, rows: list[dict], geom: dict, x_col: str = "log10_cys_uM",
            y_col: str = "delta_C") -> dict | None:
        """Ordinary least squares linear fit on finite (x, y) pairs."""
        import numpy as np

        pairs = []
        for r in rows:
            xv, yv = str(r.get(x_col, "")).strip(), str(r.get(y_col, "")).strip()
            if not xv or not yv:
                continue
            try:
                xf, yf = float(xv), float(yv)
            except ValueError:
                continue
            if math.isfinite(xf) and math.isfinite(yf):
                pairs.append((xf, yf))
        if len(pairs) < 2:
            return None
        xs = np.array([p[0] for p in pairs], dtype=float)
        ys = np.array([p[1] for p in pairs], dtype=float)
        slope, intercept = np.polyfit(xs, ys, 1)
        y_hat = slope * xs + intercept
        ss_res = float(np.sum((ys - y_hat) ** 2))
        ss_tot = float(np.sum((ys - np.mean(ys)) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
        return {
            "kind": "fit",
            "model": "ordinary_least_squares",
            "slope": float(slope),
            "intercept": float(intercept),
            "r2": float(r2),
            "x_from": float(xs.min()),
            "x_to": float(xs.max()),
            "n_points_used": len(pairs),
            "disclaimer": "Dashed line: linear regression on positive standards (fit, not measured)",
        }
