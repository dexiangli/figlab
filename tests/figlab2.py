"""Isolated checks for CLI, raw overview and project storage."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def cli(*args, ok=True):
    run = subprocess.run([sys.executable, "-I", str(ROOT/"scripts/new_figure.py"),
                          *args, "--json"], capture_output=True, encoding="utf8")
    doc = json.loads(run.stdout)
    assert doc["ok"] is ok and (run.returncode == 0) is ok, doc
    return doc


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.environ["FIGLAB_DATA_ROOT"] = tmp
    os.environ.pop("FIGLAB_EXPORT_DIR", None)
    from figlab import handoff, paths
    from figlab.overview import overview
    from figlab.spec.merge import load_spec

    assert Path(cli("--describe")["exports"]) == root/"exports"
    src = root/"20000105"
    src.mkdir()
    source = src/"sample.csv"
    source.write_text("time_s,counts\n0,1\n0.01,100\n0.02,3\n", encoding="utf8")
    args = str(src), "--kind", "ecl", "--folder", "+group"
    assert cli(*args, "--dry-run")["points"] == 3
    assert list(root.iterdir()) == [src]
    source.write_text("time_s,counts\n0,nan\n", encoding="utf8")
    cli(*args, "--dry-run", ok=False)
    assert list(root.iterdir()) == [src]
    source.write_text("time_s,counts\n0,1\n0.01,100\n0.02,3\n", encoding="utf8")
    result = cli(*args, "--no-export")
    fid = result["id"]
    spec = load_spec(fid)
    assert Path(handoff.figure_dir(spec["export"]["base"], spec)) == root/"exports"/"group"
    assert cli(fid, "--fig", "second", "--dry-run")["kind"] == "ecl"
    cli(fid, "--kind", "cv", "--fig", "second", "--dry-run", ok=False)
    cli(*args, "--no-export", ok=False)
    Path(paths.working(fid)).write_text("changed", encoding="utf8")
    assert overview(fig=fid)["curves"][0]["y"] == [1, 100, 3]
    print("FigLab 2.0 regression OK")
