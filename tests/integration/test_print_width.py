"""Figures must leave the renderer at the width their profile promises."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest
import yaml

from scripts import check_package, render_recipe
from scripts.common import SKILL_ROOT
from scripts.constants import SUPPORTED_FIGURE_TYPES

FRAME = pd.DataFrame({"name": list("ABCDE"), "value": [3.0, 5.0, 4.0, 6.0, 2.0]})


@pytest.mark.parametrize(
    "spec",
    [
        {"type": "radar"},  # square axes, so the sides are empty
        {"type": "waterfall"},
        {"type": "lollipop", "orientation": "horizontal"},
    ],
    ids=lambda spec: spec["type"],
)
def test_png_has_the_column_width_and_passes_the_audit(
    spec: dict[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    FRAME.to_csv(tmp_path / "data.csv", index=False)
    request = {
        "figure_id": "width-test",
        "research_field": "universal",
        "profile": "universal",
        "layout": "single",
        "data_paths": ["data.csv"],
        "analysis_script": None,
        "claim": "Simulated data.",
        "caption_takeaway": "Simulated data.",
        "alt_text": "Test figure.",
        "output_dir": "figures",
        "figure": {
            "source": "data.csv",
            "x": "name",
            "y": "value",
            "xlabel": "Name",
            "ylabel": "Value",
            **spec,
        },
    }
    path = tmp_path / "request.yaml"
    path.write_text(yaml.safe_dump(request), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["render-figure", "--request", str(path)])
    assert render_recipe.main() == 0
    width = plt.imread(tmp_path / "figures" / "width-test.png").shape[1]
    assert width == pytest.approx(3.35 * 600, abs=2)
    package = str(tmp_path / "figures")
    monkeypatch.setattr("sys.argv", ["check-package", "--package", package])
    assert check_package.main() == 0


def test_readme_names_every_figure_type() -> None:
    readme = (SKILL_ROOT / "README.md").read_text(encoding="utf-8")
    assert [t for t in sorted(SUPPORTED_FIGURE_TYPES) if f"`{t}`" not in readme] == []
