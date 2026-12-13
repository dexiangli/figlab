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
    if "--browser" in sys.argv:
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv:
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                subprocess.run(["node",str(ROOT/"tests/ui_smoke.mjs"),str(srv.server_port),"eis_wide"],check=True,timeout=300)
            finally:
                srv.shutdown()
