"""Entry point for Streamlit Community Cloud: interface and API in a single process."""

import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("EMBEDDED_API", "1")
os.environ.setdefault("DATA_DIR", "/tmp/document-knowledge-assistant")

runpy.run_path(str(ROOT / "ui" / "app.py"), run_name="__main__")
