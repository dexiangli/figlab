"""Fail closed on changes to release paths and public sample bytes. Run after git add."""
import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {
    "datasets/fscv_demo/ledger.json": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    "datasets/fscv_demo/raw/raw_long.csv": "3474f7cc11eadb7e1581d98f159ae42179aa18e5c2bab4ae534e48782333da09",
    "datasets/fscv_demo/raw/raw_meta.json": "f7fd344c669f91318d350c5dda9507823ce6587fae46d1ecd64fad763fa37681",
    "datasets/fscv_demo/raw/sources/FSCV_DA_concentration_series.csv": "cc964aec9035acd9beaaa5a7a5e5a5ff270af345ba36c652a7c3fda279e30f28",
    "datasets/fscv_demo/README.md": "a7301cecb248e31571987ce785fa0d3df4e44b96753b84ad65a2dffb3577876d",
    "datasets/fscv_demo/working.csv": "3474f7cc11eadb7e1581d98f159ae42179aa18e5c2bab4ae534e48782333da09",
    "figures.json": "16c2ae787bb6b954204f14c833e99a6fcfc0eb104b53141eba9c228ecd0f55d3",
    "specs/fscv_demo.json": "2b433c1bca18ffc1206f4c80997b3374e85c8e6aef6f404b876cdfd3ff9592e9"
}
def check(files):
    expected = set((ROOT/"release-files.txt").read_text(encoding="utf8").splitlines())
    if set(files) != expected:
        raise ValueError(f"Unexpected or missing files: {set(files)^expected}")
    for name, data in files.items():
        if name.startswith(("datasets/", "specs/")) or name == "figures.json":
            if hashlib.sha256(data).hexdigest() != SAMPLES.get(name):
                raise ValueError(f"Only the unmodified public demo may ship: {name}")
        elif re.search(rb"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|users)/[a-z0-9_.-]+/)", data):
            raise ValueError(f"Check local path in {name}")
    print(f"Release file list and public sample hashes OK: {len(files)} files")


if __name__ == "__main__":
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)
    names = git("ls-files", "-z").decode().strip("\0").split("\0")
    check({n:git("show", ":"+n) for n in names})
