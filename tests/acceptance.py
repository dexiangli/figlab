"""Isolated acceptance with generated data. Add --browser for the editor smoke test."""
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.environ.update(FIGLAB_DATA_ROOT=tmp, FIGLAB_EXPORT_DIR=str(root/"exports"), FIGLAB_AUTO_DELIVER="0")
    from figlab.creation import create_figure
    from figlab.web import api
    from figlab.web.server import Handler, ThreadingHTTPServer
    from figlab.overview import overview

    (root/"style_settings.json").write_text('{"configured":true}', encoding="utf8")
    source = root/"synthetic"
    source.mkdir()
    for j in range(4):
        lines = ["Synthetic example", "Freq,Zp,Zpp"]
        for i in range(81):
            angle = math.pi*i/80
            r = 15+10*j
            lines.append(f"{10**(5-i/12)},{5+r*(1-math.cos(angle))},{-r*math.sin(angle)}")
        (source/f"demo{j}.csv").write_text("\n".join(lines),encoding="utf8")
    result = create_figure("eis_wide", "eis_20000101", kind="eis", source=str(source))
    assert result["ok"] and result["points"] == 324, result
    assert len(overview(fig="eis_wide")["curves"]) == 4
    from figlab.render.presentation import load_spec, render_presentation_svg
    spec = load_spec("eis_wide")
    saved = (root/"specs/eis_wide.json").read_bytes()
    name = spec["series"][1]["curve"]
    assert render_presentation_svg(spec, name).count("-line-") == 1
    assert render_presentation_svg(spec).count("-line-") == 4
    assert (root/"specs/eis_wide.json").read_bytes() == saved
    report = api.re_render("eis_wide", full=True, interactive=False, deliver=True)
    assert report["ok"] and report["project_file"]["ok"], report
    print("Synthetic EIS: export and verification passed", flush=True)
    from figlab import project
    from figlab.spec.merge import load_preset
    from figlab.web.server import plate_file
    from unittest.mock import patch, Mock
    import io
    import json
    aqua = load_preset("aqua")
    assert aqua["style"]["spines"] == "all" and aqua["style"]["tick_pt"] == 7.5
    folder = project.load()["figures"][0]["folder"]
    plate = root / "outputs" / "test_plate"
    plate.mkdir()
    svg = render_presentation_svg(spec).encode()
    (plate / "plate.svg").write_bytes(svg)
    from PIL import Image
    Image.new("RGB", (80, 40), "white").save(plate / "plate.png")
    assert plate_file("test_plate", "svg") is None
    for title in ("Original", "Updated"):
        project.register_plate(folder, "test_plate", title, ["eis_wide"])
    entries = project.snapshot()["folders"][0]["plates"]
    assert len(entries) == 1 and entries[0]["title"] == "Updated"
    assert plate_file("test_plate", "svg").read_bytes() == svg
    assert plate_file("../test_plate", "svg") is None
    assert plate_file("test_plate", "json") is None
    handler = Mock()
    handler.path = "/api/clipboard"
    body = json.dumps({"projectPlate": "test_plate"}).encode()
    handler.rfile = io.BytesIO(body)
    handler.headers = {"Content-Length": str(len(body)), "Content-Type": "application/json",
                       "Host": "localhost", "Origin": "http://localhost"}
    with patch("figlab.web.clipboard.copy_svg") as copy:
        Handler._do_post(handler)
        copy.assert_called_once_with(svg)
        assert handler._send.call_args.args[0] == 200
    print("Aqua preset, plate lookup, registration and vector clipboard passed")
    if "--browser" in sys.argv:
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv:
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                subprocess.run(["node",str(ROOT/"tests/ui_smoke.mjs"),str(srv.server_port),"eis_wide"],check=True,timeout=300)
            finally:
                srv.shutdown()

    request = dict(op="trash-plan", kind="folder", id=folder)
    plan = api.project_op(request)
    assert plan["ok"] and plan["datasets"] and plan["exports"], plan
    stale = dict(request, op="trash", token=plan["token"])
    other = project.new_folder("Other")["id"]
    assert not api.project_op(stale)["ok"]
    clone = dict(spec, id="shared")
    clone["export"] = dict(spec["export"], base="other", dir="outputs/shared")
    (root/"specs/shared.json").write_text(json.dumps(clone), encoding="utf8")
    project.ensure("shared", folder=other)
    plan = api.project_op(request)
    assert not plan["datasets"] and plan["shared"]
    commit = dict(request, op="trash", token=plan["token"])
    with patch("figlab.trash.recycle", side_effect=OSError("busy")):
        assert not api.project_op(commit)["ok"]
        assert len(project.load()["figures"]) == 2
    with patch("figlab.trash.recycle") as move:
        result = api.project_op(commit)
        assert result["ok"] and result["removed"] == ["eis_wide"], result
        assert all(root in path.parents and "datasets" not in path.parts for path in move.call_args.args[0])
        assert [f["id"] for f in project.load()["figures"]] == ["shared"]
    print("Deletion: stale plan, shared data, failure and membership passed")
