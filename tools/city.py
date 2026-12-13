"""From the repository root, run python tools/city.py --help."""
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
if __name__=="__main__":
    cmd=["docker","compose","exec","-T","city-simulator","python","-m","app.city.lab",*sys.argv[1:]]
    raise SystemExit(subprocess.run(cmd,cwd=ROOT).returncode)
