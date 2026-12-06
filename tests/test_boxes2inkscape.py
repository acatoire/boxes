"""scripts/boxes2inkscape writes one valid Inkscape extension (.inx) per generator."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parent.parent


def test_boxes2inkscape_writes_valid_inx(tmp_path: Path) -> None:
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "boxes2inkscape"), str(tmp_path)],
                            capture_output=True, text=True, cwd=ROOT, check=False)
    assert result.returncode == 0, result.stderr

    files = sorted(tmp_path.glob("boxes.py.*.inx"))
    assert len(files) > 100
    for path in files:
        etree.parse(str(path))  # raises on invalid XML

    params = {p.get("name"): p for p in etree.parse(str(tmp_path / "boxes.py.ABox.inx")).iter("{*}param")}
    assert params["thickness"].get("type") == "float"  # FloatStepper
    assert params["outside"].get("type") == "bool"  # BoolArg
    assert params["bottom_edge"].get("type") == "optiongroup"
