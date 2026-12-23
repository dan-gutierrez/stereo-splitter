import subprocess
import sys

from conftest import ROOT


def test_design_system_has_the_values_of_the_page():
    check = subprocess.run([sys.executable, ROOT / "tools/design_system.py", "--check"],
                           capture_output=True, text=True)
    assert check.returncode == 0, check.stderr
