"""只读总览。单张图只取一个数据集，仪器文件按明确指定的一种格式读取。"""
import csv
import json
import math
import re
import struct
from pathlib import Path

from . import paths, project
from .creation import check_id
from .spec.merge import AXIS_TITLES, DATA_AXES, load_spec


def instrument_files(dataset, reader):
    root = Path(paths.sources_dir(dataset))
    if reader not in ("yit10", "chi_cv"):
        raise ValueError("未配置可用的原始文件读取器")
    pattern = "*.yit" if reader == "yit10" else "*.csv"
    def key(p):
        return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.name)]
    for p in sorted(root.glob(pattern), key=key):
        if reader == "yit10":
            # Only the 40-byte header / 10 ms / uint32 / 78-byte trailer variant.
            data = p.read_bytes()
            if len(data) < 122:
                raise ValueError(f"{p.name} 文件过短")
            step, scale, _, n, n2, n3 = struct.unpack_from("<6I", data, 16)
            if (step, scale) != (10, 1000) or n != n2 or n != n3 or len(data) != 118 + 4*n:
                raise ValueError(f"{p.name} 不是已核对的 10 ms YIT 格式")
            yield p.name, [i/100 for i in range(n)], struct.unpack_from(f"<{n}I", data, 40)
        else:
            _, header, body = p.read_bytes().partition(b"Potential/V, Current/A")
            if not header:
                raise ValueError(f"{p.name} 缺少 CHI 电位和电流列")
            x, y = [], []
            for line in body.splitlines():
                if line.strip():
                    a, b = line.split(b",")
                    x.append(float(a))
                    y.append(float(b)*1e6)
            yield p.name, x, y


def snapshot(dataset, kind):
    # 原始量：阻抗不用负虚部，MS 不转成派生的电容倒数平方。
    x, y = {"eis": ("Zp_ohm", "Zpp_ohm"), "mott_schottky": ("potential_V", "Zpp_ohm")}.get(
        kind, DATA_AXES[kind])
    groups = {}
    with open(paths.raw_long(dataset), encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            xs, ys, indices = groups.setdefault(row["curve"], ([], [], []))
            xs.append(float(row[x]))
            ys.append(float(row[y]))
            indices.append(int(row["point_index"]))
    return [{"name": name, "x": xs, "y": ys, "index": indices}
            for name, (xs, ys, indices) in groups.items()]


def overview(key="", fig=""):
    cfg = Path(paths.ROOT) / "overviews.json"
    entries = json.loads(cfg.read_text(encoding="utf-8-sig")) if cfg.exists() else {}
    figure = next((f for f in project.load()["figures"] if f["id"] == fig), None)
    folder = figure["folder"] if figure else ""
    choices = {k: v["title"] for k, v in entries.items() if v.get("folder") == folder}
    if figure:
        dataset = load_spec(fig)["data"]["dataset"]
        check_id(dataset)
        if Path(paths.raw_meta(dataset)).exists() and Path(paths.raw_long(dataset)).exists():
            choices["current"] = "当前数据集快照 · " + dataset
    key = key or next(iter(choices), "")
    if not key or (key not in entries and key not in choices):
        raise ValueError("暂无该数据集的原始快照")
    if key == "current":
        if not figure or key not in choices:
            raise ValueError("请从单图打开快照")
        kind = json.loads(Path(paths.raw_meta(dataset)).read_text(encoding="utf-8-sig"))["spectrum"]
        curves = snapshot(dataset, kind)
        note = "按入库时的快照显示，包含后来排除的点。快照可能来自已经处理的文件。"
    else:
        entry = entries[key]
        dataset, reader = entry["dataset"], entry["reader"]
        check_id(dataset)
        kind = {"yit10": "ecl", "chi_cv": "cv"}[reader]
        choices.update({k: v["title"] for k, v in entries.items() if v["folder"] == entry["folder"]})
        curves = [{"name": name, "x": x, "y": y, "note": entry.get("notes", {}).get(name, "")}
                  for name, x, y in instrument_files(dataset, reader)]
        note = ("YIT 原始计数 · 10 ms 采样 · 从 0 s 起算" if kind == "ecl"
                else "CHI 原始扫描顺序 · 电流由 A 换算为 µA · 不合并循环")
    if not curves:
        raise ValueError("没有可显示的曲线")
    for c in curves:
        if not c["x"] or not all(math.isfinite(v) for field in ("x", "y") for v in c[field]):
            raise ValueError(c["name"] + " 含空值或非有限数")
    axes = {"eis": ("Z' (Ω)", "Z'' (Ω)"), "mott_schottky": ("Potential (V)", "Z'' (Ω)"),
            "ecl": ("Time (s)", "Counts") if key == "current" else AXIS_TITLES["ecl"]}.get(kind, AXIS_TITLES[kind])
    return dict(choices=choices, selected=key, axes=axes, dataset=dataset, note=note, curves=curves)
