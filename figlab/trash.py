"""Delete only through the system trash. Never copy files to a FigLab archive."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
from threading import Lock
import uuid

from . import paths, project, handoff
from .spec.merge import sanitize_base

_lock = Lock()


def _windows_trash(files):
    # IFileOperation with FOFX_RECYCLEONDELETE (Windows 8+).
    c = ctypes
    ptr = c.c_void_p
    ole = c.OleDLL("ole32")
    shell = c.OleDLL("shell32")

    def guid(value):
        return c.create_string_buffer(uuid.UUID(value).bytes_le)

    def call(obj, slot, *types):
        addr = c.cast(obj, c.POINTER(c.POINTER(ptr))).contents[slot]
        return c.WINFUNCTYPE(c.HRESULT, ptr, *types)(addr)

    def release(obj):
        addr = c.cast(obj, c.POINTER(c.POINTER(ptr))).contents[2]
        c.WINFUNCTYPE(c.c_ulong, ptr)(addr)(obj)

    ole.CoInitializeEx(None, 2)
    op = ptr()
    try:
        ole.CoCreateInstance(guid("3ad05575-8857-4850-9277-11b85bdb8e09"), None, 1,
                             guid("947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8"), c.byref(op))
        # recycle, stop on error, no UI, no recursive junction traversal
        call(op, 5, c.c_uint)(op, 0x00080000 | 0x00100000 | 0x0614 | 0x8000)
        for path in files:
            item = ptr()
            shell.SHCreateItemFromParsingName(str(path), None,
                guid("43826d1e-e718-42ee-bc55-a1e261c37bfe"), c.byref(item))
            try:
                call(op, 18, ptr, ptr)(op, item, None)
            finally:
                release(item)
        call(op, 21)(op)
        aborted = c.c_int()
        call(op, 22, ptr)(op, c.byref(aborted))
        if aborted.value:
            raise OSError("系统取消了回收操作")
    finally:
        if op:
            release(op)
        ole.CoUninitialize()


def recycle(files):
    if not files:
        return
    if os.name == "nt":
        _windows_trash(files)
    else:
        from send2trash import send2trash
        send2trash([str(p) for p in files])
    if any(p.exists() for p in files):
        raise OSError("部分文件未移入回收站，请关闭占用文件后重试")


def _child(root, name):
    if not name or name in (".", "..") or any(c in name for c in "/\\:"):
        raise ValueError("不安全的文件名")
    p = Path(root) / name
    if p.is_symlink() or p.resolve() != Path(root).resolve() / name:
        raise ValueError("请先检查链接路径 " + str(p))
    return p


def _plan(tree, kind, key):
    if kind not in ("folder", "figure") or not key:
        raise ValueError("请指定课题或图")
    folder = next((f for f in tree["folders"] if f["id"] == key), None) if kind == "folder" else None
    rows = [f for f in tree["figures"] if f["folder" if kind == "folder" else "id"] == key]
    if (kind == "folder" and not folder) or (kind == "figure" and not rows):
        raise ValueError("项目已变化，请刷新")
    ids = {r["id"] for r in rows}
    specs = {p.stem: json.loads(p.read_text(encoding="utf-8-sig"))
             for p in Path(paths.SPECS).glob("*.json")}
    datasets, shared, protected, outputs, exports = set(), set(), set(), set(), set()
    for name, spec in specs.items():
        ds = spec.get("data", {}).get("dataset")
        if ds:
            (datasets if name in ids else shared).add(ds)
        out = spec.get("export", {})
        directory = Path(paths.absolute(out.get("dir") or os.path.join(paths.OUTPUTS, name))).resolve()
        if name not in ids:
            protected.add(directory)
        elif directory == _child(paths.OUTPUTS, name).resolve():
            outputs.add(_child(paths.OUTPUTS, name))

    root = Path(handoff.out_root()).resolve()
    # Only collect files produced by this figure. A folder can also contain personal files.
    owned, others = set(), set()
    for row in tree["figures"]:
        name = row["id"]
        spec = specs.get(name, {})
        out = spec.get("export", {})
        if out.get("handoff_root") or not out.get("base"):
            continue
        base = sanitize_base(out["base"])
        d = Path(handoff.figure_dir(base, spec)).resolve()
        if root in d.parents:
            (owned if name in ids else others).add((d, base.casefold()))
    if root.is_dir():
        for file in root.rglob("*.figlab"):
            if root not in file.resolve().parents or file.is_symlink():
                continue
            try:
                item = json.loads(file.read_text(encoding="utf-8-sig"))
                owner = item.get("id") if isinstance(item, dict) else None
            except (OSError, ValueError):
                owner = None
            (owned if owner in ids else others).add((file.parent, file.stem.casefold()))
    for d, base in owned - others:
        if d.is_dir():
            for file in d.iterdir():
                if (file.is_file() and not file.is_symlink() and file.stem.casefold() == base
                        and file.suffix.lower() in {".figlab", ".pdf", ".png", ".svg", ".tif",
                                                   ".tiff", ".pptx", ".emf", ".jpg", ".eps"}):
                    exports.add(file)
    if folder and folder["id"] != project.DEFAULT_FOLDER:
        name = sanitize_base(folder["name"])
        if sum(sanitize_base(f["name"]).casefold() == name.casefold() for f in tree["folders"]) == 1:
            directory = _child(root, name)
            if directory.is_dir():
                shortcut = directory / "打开 FigLab 制图台.url"
                if shortcut.is_file() and not shortcut.is_symlink() and shortcut.read_bytes() == (
                        b"[InternetShortcut]\r\nURL=http://127.0.0.1:8778/\r\n"):
                    exports.add(shortcut)
                children = list(directory.iterdir())
                if all(p in exports for p in children):
                    exports.difference_update(children)
                    exports.add(directory)
    pending = sorted(exports) + sorted(p for p in outputs if p.resolve() not in protected)
    for ds in sorted(datasets - shared):
        pending.extend([_child(paths.DATASETS, ds), _child(paths.HISTORY, ds + ".json"),
                        _child(paths.HISTORY, ds)])
    pending.extend(_child(paths.SPECS, name + ".json") for name in sorted(ids))
    files = [p for p in dict.fromkeys(pending) if p.exists()]
    payload = [tree, kind, key, [(str(p), p.stat().st_mtime_ns) for p in files]]
    token = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    info = dict(ok=True, token=token, titles=[f.get("title") or f["id"] for f in rows],
                datasets=sorted(datasets - shared), shared=sorted(datasets & shared),
                files=[str(p) for p in files], exports=len(exports))
    return info, ids, files


def operation(body):
    with _lock:
        try:
            kind, key = body["kind"], body["id"]
            tree = project.load()
            info, ids, files = _plan(tree, kind, key)
            if body["op"] == "trash-plan":
                return info
            if body.get("token") != info["token"]:
                raise ValueError("项目内容已变化，请重新确认删除范围")
            recycle(files)
            tree["figures"] = [f for f in tree["figures"] if f["id"] not in ids]
            if kind == "folder":
                tree["folders"] = [f for f in tree["folders"] if f["id"] != key]
            project.save(tree)
            return {"ok": True, "removed": sorted(ids), "project": project.snapshot()}
        except (OSError, ValueError, KeyError, ImportError) as exc:
            return {"ok": False, "error": "删除未完成，请检查回收站及文件占用情况：" + str(exc)}
