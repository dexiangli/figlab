"""FigLab 脚本入口。--describe 查看本机能力，--json 用于自动化。"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def run(args):
    from figlab.creation import capabilities, check_id, create_figure
    from figlab import paths
    if args.describe:
        return {"ok": True, **capabilities()}
    if not args.src:
        raise ValueError("请提供数据集 ID、文件、ZIP 或目录")
    src = Path(args.src)
    source = str(src) if src.exists() else None
    kind = args.kind
    if source is None:
        check_id(args.src)
        if args.id or not Path(paths.working(args.src)).is_file():
            raise ValueError("请核对源路径或已有数据集 ID，--id 仅用于导入")
        dataset = args.src
    else:
        kind = kind or "eis"
        dataset = args.id
        if not dataset:
            dates = re.findall(r"20[0-9]{6}", src.name) or re.findall(r"20[0-9]{6}", str(src))
            if len(set(dates)) != 1:
                raise ValueError("未找到唯一数据日期，请用 --id 指定 谱型_YYYYMMDD")
            datetime.strptime(dates[0], "%Y%m%d")
            dataset = f"{kind}_{dates[0]}"
    options = json.loads(Path(args.options).read_text(encoding="utf-8-sig")) if args.options else {}
    result = create_figure(args.fig or dataset, dataset, source=source, kind=kind,
                           preset=args.preset, folder=args.folder, options=options,
                           dry_run=args.dry_run, force=args.force)
    if not result["ok"] or args.dry_run or args.no_export:
        return result
    from figlab.web import api
    try:
        out = api.re_render(result["id"], full=True, deliver=True, interactive=False)
        result.update(out)
    except Exception as exc:
        result.update(ok=False, error=f"单图已保存，导出失败：{exc}")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = Parser(description="导入数据或复用工作表，按课题建图、导出并核验")
    parser.add_argument("src", nargs="?", help="文件、目录、ZIP 或数据集 ID")
    parser.add_argument("--describe", action="store_true", help="查询能力、课题和路径")
    parser.add_argument("--kind", help="新数据默认 eis，已有数据自动识别")
    parser.add_argument("--id", help="新数据集 ID")
    parser.add_argument("--fig", help="新图 ID")
    parser.add_argument("--folder", default="", help="课题名称或 ID，+名称 可创建课题")
    parser.add_argument("--preset", default="inhouse", help="默认继承个人设置")
    parser.add_argument("--options", help="单图覆盖参数 JSON 文件")
    parser.add_argument("--force", action="store_true", help="重新摄取，会覆盖原始快照和台账")
    parser.add_argument("--no-export", action="store_true", help="只保存可编辑图")
    parser.add_argument("--dry-run", action="store_true", help="解析并校验计划，不写项目")
    parser.add_argument("--json", action="store_true", help="返回单个 UTF-8 JSON 对象")
    machine = "--json" in sys.argv
    if machine:
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = run(parser.parse_args())
    except Exception as exc:
        result = {"ok": False, "error": str(exc), "type": type(exc).__name__}
    print(json.dumps(result, ensure_ascii=False, indent=None if machine else 2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
