# -*- coding: utf-8 -*-
"""Standardized 12.8 x 8.0 cm SVG renderer for direct PowerPoint vector paste.

All figures share identical outer canvas (12.8 x 8.0 cm), identical main plot
frame (left=17%, top=17%, width=68%, height=65%), unified spines/ticks, and
identical typography (axis title 14 pt, ticks 12 pt, insets/labels 10 pt) with
outlined text paths (svg.fonttype = 'path').
"""
from __future__ import annotations

import copy
import io
import re

from matplotlib import rc_context
from matplotlib.text import Text

from ..spec.merge import load_spec
from .engine import close, prepare

PPT_PAGE = {"w_cm": 12.8, "h_cm": 8.0}
PPT_LAYER = {"left": 17.0, "top": 17.0, "width": 68.0, "height": 65.0}


def presentation_spec(spec: dict, curve: str | None = None) -> dict:
    """Adapt any figure spec to the standardized 12.8 x 8.0 cm PPT layout."""
    s = copy.deepcopy(spec)
    data = s.setdefault("data", {})
    st = s.setdefault("style", {})
    axis = s.setdefault("axis", {})
    if curve is not None:
        if not any(row["curve"] == curve and row.get("include", True) for row in s["series"]):
            raise ValueError("预览曲线不存在或已经隐藏，请重新选择")
        for row in s["series"]:
            row["include"] = row["curve"] == curve
        if st.get("fscv_peak_table_curve") != curve:
            st.pop("fscv_peak_table_curve", None)

    s["page"] = dict(PPT_PAGE)
    s["layer"] = dict(PPT_LAYER)

    st["title_pt"] = 14.0
    st["tick_pt"] = 12.0
    st["spines"] = "all"
    st["tick_dir"] = "in"
    st["line_width_pt"] = max(float(st.get("line_width_pt", 0.9)), 1.35)
    st["marker_size_pt"] = max(float(st.get("marker_size_pt", 3.8)), 5.8)
    st["frame_line_width_pt"] = max(float(st.get("frame_line_width_pt", 0.5)), 0.75)
    st["presentation_mode"] = True
    st["inset_pt"] = 10.0

    for t in s.get("texts") or []:
        t["size_pt"] = 10.0
        if t.get("id") == "replicates":
            t["nx"] = 0.85
            t["ny"] = 0.145
            t["ha"] = "right"
    if data.get("linear_with_log_inset") or data.get("log_response_inset"):
        data["inset_bounds"] = [0.35, 0.40, 0.59, 0.52]
    if data.get("selectivity_inset") or data.get("relative_response_labels"):
        data["inset_bounds"] = [0.47, 0.66, 0.51, 0.28]
        axis["y_to"] = max(16.0, float(axis["y_to"]))
        if axis.get("category_labels"):
            axis["category_labels"] = [label.replace(" +\n", "+")
                                       for label in axis["category_labels"]]
    if data.get("calibration_inset_csv"):
        data["inset_bounds"] = [0.53, 0.63, 0.44, 0.30]
        axis["y_to"] = max(13.0, float(axis["y_to"]))
    if data.get("spectrum") == "photothermal" and data.get("recorded_time_limit_s") is not None:
        axis["x_to"] = max(float(axis["x_to"]), float(data["recorded_time_limit_s"]) + 60)
    return s


def render_presentation_svg(fig_or_spec, curve=None) -> str:
    """Render standardized 12.8 x 8.0 cm SVG with outlined text paths for PPT."""
    spec = load_spec(fig_or_spec) if isinstance(fig_or_spec, str) else fig_or_spec
    pspec = presentation_spec(spec, curve)
    built = prepare(pspec)
    try:
        if pspec["style"].get("font_weight") == "bold":
            for artist in built["fig"].findobj(match=Text):
                artist.set_fontweight("bold")
        buf = io.StringIO()
        with rc_context({"svg.fonttype": "path", "svg.hashsalt": "figlab-ppt"}):
            built["fig"].savefig(buf, format="svg", bbox_inches=None, metadata={"Date": None})
        svg = buf.getvalue()
        # Ensure explicit root transparent rect inside svg viewBox for PPT paste fidelity
        svg = re.sub(
            r'(<g id="figure_1">)',
            r'\1\n  <rect x="0" y="0" width="100%" height="100%" fill="#FFFFFF" fill-opacity="0.001"/>',
            svg,
            count=1,
        )
        return svg
    finally:
        close(built)
