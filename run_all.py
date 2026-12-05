"""Rebuild every output from data/raw/: runs analysis/NN_*.py in order."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
scripts = sorted((ROOT / "analysis").glob("[0-9][0-9]_*.py"))
for s in scripts:
    subprocess.run([sys.executable, str(s)], cwd=ROOT, check=True)
print(f"done: {len(scripts)} script(s)")
