# -*- coding: utf-8 -*-
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

sys.path.insert(0, os.path.dirname(__file__))
from report import generate
from calculator import calculate
print("PYTHONUTF8 =", os.environ.get("PYTHONUTF8"))
print("All imports OK under auto-restart")
