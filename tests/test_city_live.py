import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    os.environ.get("STACK_TEST_RUNTIME") == "1",
    "requires the running course Compose stack",
)
class LiveCityTests(unittest.TestCase):
    def test_real_mqtt_postgres_and_device(self):
        subprocess.run(
            [sys.executable, str(ROOT / "tools/city_smoke.py")],
            cwd=ROOT,
            check=True,
            timeout=100,
        )
