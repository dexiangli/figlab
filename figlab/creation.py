"""网页、脚本和 Python 调用共享的单图入口。"""
import json
import math
import os
import re
from pathlib import Path

from . import __version__, paths, project
from .data import NUMERIC_COLUMNS, SPECTRUM_COLUMNS
from .data.dataset import Dataset, read_long
from .data.ingest import PARSERS
from .process.base import REGISTRY
from .spec.merge import AXIS_TITLES, DATA_AXES, build_spec, load_spec, save_spec
from .spec.schema import PRESET_NAMES, validate, validate_plan

PLOT_KINDS = sorted(REGISTRY.keys() & DATA_AXES.keys() & AXIS_TITLES.keys()
                    & SPECTRUM_COLUMNS.keys())
OPTIONS = {"page": ("w_cm", "h_cm"),
           "axis": ("x_title", "y_title", "x_from", "x_to", "x_inc", "y_from", "y_to", "y_inc"),
           "style": ("tick_pt", "title_pt", "line_width_pt", "marker_size_pt",
                     "frame_line_width_pt", "connect", "grid", "show_tick_marks")}


def capabilities():
    from .spec.preferences import settings
    from .handoff import out_root
    return {"version": __version__, "exports": out_root(), "folders": project.load()["folders"],
            "data_root": paths.ROOT, "personal_style": bool(settings().get("configured")),
            "presets": PRESET_NAMES, "options": OPTIONS,
            "kinds": {k: {"import": k in PARSERS, "axes": AXIS_TITLES[k],
                          "numeric_columns": NUMERIC_COLUMNS[k],
                          "parser": PARSERS[k].__name__ if k in PARSERS else None}
                      for k in PLOT_KINDS}}


def check_options(options):
    if not isinstance(options, dict):
        raise ValueError("单图参数应为 JSON 对象")
    for group, fields in options.items():
        if group not in OPTIONS or not isinstance(fields, dict):
            raise ValueError(f"无效的参数组 {group}，用 --describe 查询")
        for key, value in fields.items():
            if key not in OPTIONS[group]:
                raise ValueError(f"未知参数 {group}.{key}，用 --describe 查询")
            if key in ("x_title", "y_title"):
                valid = isinstance(value, str) and re.search(r"\S.+(?:[（(\[].+[）)\]]|Ω|°|%)", value)
            elif key in ("grid", "show_tick_marks"):
                valid = type(value) is bool
            elif key == "connect":
                valid = value in ("scatter", "segment", "smooth")
            else:
                valid = type(value) in (int, float) and math.isfinite(value)
                if group == "page":
                    valid = valid and 3 <= value <= 30
                if group != "axis" or key.endswith("_inc"):
                    valid = valid and value > 0
            if not valid:
                raise ValueError(f"无效的 {group}.{key}，轴标题请含量名和单位（如 Time (s)）")


def check_id(name):
    if not re.fullmatch(r"[\w-]+", name) or re.fullmatch(
            r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name, re.I):
        raise ValueError(f"无效 ID {name!r}，请使用字母、数字、下划线或连字符")


def _same_dataset(fig_id, dataset):
    try:
        return load_spec(fig_id).get("data", {}).get("dataset") == dataset
    except (OSError, ValueError):
        return False


def create_figure(fig_id, dataset, *, source=None, kind=None, preset="inhouse",
                  folder="", options=None, dry_run=False, force=False, note=""):
    """source 为空时复用工作表。所有可预判错误都在登记项目前返回。"""
    check_id(fig_id)
    check_id(dataset)
    tree = project.load()
    if os.path.exists(paths.spec_file(fig_id)) or any(
            f["id"].casefold() == fig_id.casefold() for f in tree["figures"]):
        raise ValueError("窗口 ID 已存在，请用 --fig 指定新 ID")
    if not folder and len(tree["folders"]) > 1 and source is None:
        prior = {f["folder"] for f in tree["figures"]
                 if os.path.isfile(paths.spec_file(f["id"])) and
                 _same_dataset(f["id"], dataset)}
        if len(prior) == 1:
            folder = prior.pop()
    if not folder and len(tree["folders"]) > 1:
        raise ValueError("请用 --folder 指定课题名称或 ID，--describe 可列出课题")
    new_folder = ""
    if folder and not any(f["id"] == folder for f in tree["folders"]):
        matches = [f["id"] for f in tree["folders"] if f["name"] == folder]
        if not matches and folder.startswith("+") and folder[1:].strip():
            new_folder = folder[1:].strip()
            folder = next((f["id"] for f in tree["folders"] if f["name"] == new_folder), "")
            if folder:
                new_folder = ""
        elif len(matches) == 1:
            folder = matches[0]
        else:
            raise ValueError("未知或重名课题，请指定已有文件夹 ID 或用 +名称 新建")
    if preset not in PRESET_NAMES:
        raise ValueError("未知预设")
    options = {} if options is None else options
    check_options(options)
    if source is None:
        if force:
            raise ValueError("--force 仅用于重新导入原始数据")
        meta = json.loads(Path(paths.raw_meta(dataset)).read_text(encoding="utf-8-sig"))
        actual = meta.get("spectrum", "eis")
        if kind and kind != actual:
            raise ValueError(f"数据集谱型为 {actual}，与指定的 {kind} 不符")
        kind = actual
    if kind not in PLOT_KINDS:
        raise ValueError("请用 --kind 指定支持的谱型，见 --describe")
    if source is not None:
        if kind not in PARSERS:
            raise ValueError(f"{kind} 仅支持复用已有数据集")
        if os.path.exists(paths.dataset_dir(dataset)) and not force:
            raise ValueError("数据集已存在，请直接传数据集 ID 复用或用 --id 换名")
        ds = Dataset(dataset, kind)
        prepared = ds.parse_sources(source)
        _, rows, meta = prepared
        if any(s["status"] == "ingested" and not s["points"] for s in meta["sources"]):
            raise ValueError("源文件存在空曲线，请检查数据格式")
    else:
        rows = read_long(paths.working(dataset), kind)
    curves = {}
    for index, row in enumerate(rows, 1):
        name = row.get("curve")
        if not name or not name.strip():
            raise ValueError(f"第 {index} 个点缺少曲线名")
        curves[name] = None
        if source is not None:
            for col in NUMERIC_COLUMNS[kind]:
                try:
                    if not math.isfinite(float(row[col])):
                        raise ValueError
                except (ValueError, KeyError, TypeError):
                    raise ValueError(f"{name} 第 {index} 个点缺少有效数值 {col}") from None
    if not curves:
        raise ValueError("没有可绘制的数据点，请检查文件格式和谱型")
    overrides = dict(options)
    if dataset == "fscv_demo" and kind == "fscv" and source is None:
        overrides["data"] = {"break_before_point": [1502]}
        overrides["axis"] = {**load_spec("fscv_demo")["axis"], **options.get("axis", {})}
        overrides["style"] = {"fscv_peak_table_curve": "DA 2.00 μM", **options.get("style", {})}
    spec = build_spec(fig_id, dataset, list(curves), preset=preset, spectrum=kind,
                      overrides=overrides, note=note)
    if kind in ("cv", "response", "ecl"):
        for item in spec["series"]:
            item["name"] = item["curve"]
    check = validate_plan if source is not None else validate
    result = check(spec, set(curves))
    if not result["ok"]:
        return result
    if not dry_run:
        if source is not None:
            ds.store_sources(prepared, force, reason="FigLab 单图导入")
            result = validate(spec, set(curves))
            if not result["ok"]:
                return result
        if new_folder:
            folder = project.new_folder(new_folder)["id"]
        save_spec(spec, register=False)
        project.ensure(fig_id, preset, title=spec["export"]["base"], folder=folder)
    return {**result, "id": fig_id, "dataset": dataset, "kind": kind,
            "curves": list(curves), "points": len(rows), "dry_run": dry_run,
            "folder": folder or new_folder or tree["folders"][0]["id"], "page": spec["page"],
            "axis": spec["axis"], "preset": preset,
            "spec": paths.portable(paths.spec_file(fig_id)),
            "working": spec["data"]["working_csv"], "source_totals": meta.get("totals")}
