"""``mutmut export-results`` writes the results of the last run as JSON."""

from __future__ import annotations

import json

from click.testing import CliRunner

import mutmut
from mutmut.__main__ import _run
from mutmut.__main__ import cli


def test_export_results_after_a_run(tmp_path, monkeypatch):
    (tmp_path / "src" / "calc").mkdir(parents=True)
    (tmp_path / "src" / "calc" / "__init__.py").write_text("def add(a, b):\n    return a + b\n\n\ndef untested(x):\n    return x + 1\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_calc.py").write_text("from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")
    (tmp_path / "pyproject.toml").write_text("[tool.mutmut]\n")
    monkeypatch.chdir(tmp_path)
    try:
        mutmut._reset_globals()
        _run([], None)

        mutmut._reset_globals()
        result = CliRunner().invoke(cli, ["export-results", "--output", "results.json"])
        assert result.exit_code == 0, result.output
        report = json.loads((tmp_path / "results.json").read_text())

        assert report["schema_version"] == 1
        by_name = {m["name"]: m for m in report["mutants"]}
        add = by_name["calc.x_add__mutmut_1"]
        assert add["path"] == "src/calc/__init__.py"
        assert add["line"] == 2
        assert add["status"] == "killed"
        assert add["covered_by"] == ["tests/test_calc.py::test_add"]
        assert isinstance(add["duration_seconds"], float)
        assert "diff" not in add
        untested = by_name["calc.x_untested__mutmut_1"]
        assert untested["status"] == "no tests"
        assert untested["covered_by"] == []

        mutmut._reset_globals()
        result = CliRunner().invoke(cli, ["export-results", "--diffs"])
        assert result.exit_code == 0, result.output
        (add,) = [m for m in json.loads(result.output)["mutants"] if m["name"] == "calc.x_add__mutmut_1"]
        assert "a - b" in add["diff"]
    finally:
        mutmut._reset_globals()
