"""Fabricated hashes and measurements test the comparator only."""
import hashlib
import json
import runpy
from pathlib import Path

import pytest

tool = runpy.run_path(str(Path(__file__).resolve().parents[1] / "qa-evidence/phase1/parity.py"))
evaluate = tool["evaluate"]
expected = {k: "b" * len(v) for k, v in tool["REFERENCE"].items()}


def cell(metric="ms", value=100, *, candidate=False):
    block = [value] * 40 if metric in tool["PERF"] else value
    return dict(build=expected if candidate else tool["REFERENCE"],
                context={k: "c" * 64 for k in tool["CONTEXT"]},
                metric=metric, blocks=[block, block, block])


@pytest.mark.parametrize("metric,base,bad", [
    ("exact", "a" * 64, "d" * 64), ("scalar", 0.4, 0.40000000000001),
    ("ms", 100, 101), ("bytes", 1024, 1025), ("per_second", 100, 99),
])
def test_single_block_regression(metric, base, bad):
    ref, new = cell(metric, base), cell(metric, base, candidate=True)
    assert evaluate(ref)["status"] == "NOT RUN"
    assert evaluate(ref, new, expected)["status"] == "PASS"
    new["blocks"][2] = cell(metric, bad)["blocks"][0]
    assert evaluate(ref, new, expected)["status"] == "FAIL"
    ref["blocks"][0] = cell(metric, bad if metric not in tool["PERF"] else 1)["blocks"][0]
    assert evaluate(ref)["status"] == "BLOCKED"


def test_budget_and_tail():
    ref, new = cell(), cell(candidate=True)
    ref["blocks"][0] = [95] * 40
    new["blocks"][0] = [100] * 37 + [106] * 3
    result = evaluate(ref, new, expected)
    assert result["status"] == "FAIL"
    assert result["percentiles"]["p95"]["limit"] == 105
    assert result["percentiles"]["p50"]["outside"] == []
    assert evaluate(cell("api250", 501), cell("api250", 501, candidate=True),
                    expected)["status"] == "FAIL"
    new = cell("per_second", candidate=True)
    new["blocks"][1] = [99, 99] + [100] * 38
    assert evaluate(cell("per_second"), new, expected)["status"] == "FAIL"


@pytest.mark.parametrize("bad", [None, True, 0, -1, "1", float("nan"), float("inf")])
def test_invalid_measurements(bad):
    for metric in ("ms", "bytes"):
        with pytest.raises(ValueError):
            evaluate(cell(metric, bad))


def test_identities_and_shape():
    for key in tool["CONTEXT"]:
        new = cell(candidate=True)
        new["context"][key] = "e" * 64
        with pytest.raises(ValueError):
            evaluate(cell(), new, expected)
    for key in expected:
        wrong = {**expected, key: "a" * len(expected[key])}
        with pytest.raises(ValueError):
            evaluate(cell(), cell(candidate=True), wrong)
    with pytest.raises(ValueError):
        evaluate(cell(), cell(), tool["REFERENCE"])
    with pytest.raises(ValueError):
        evaluate(cell(candidate=True))
    with pytest.raises(ValueError):
        evaluate(cell(), cell("bytes", candidate=True), expected)
    for bad in [[], [[1]] * 3, [True] * 3]:
        with pytest.raises(ValueError):
            evaluate({**cell(), "blocks": bad})


def test_cli(tmp_path, capsys):
    ref, new, build = [tmp_path / name for name in ("ref", "new", "build")]
    ref.write_text(json.dumps(cell()))
    new.write_text(json.dumps(cell(candidate=True)))
    build.write_text(json.dumps(expected))
    args = [str(ref), "--candidate", str(new), "--expected", str(build),
            "--pin", hashlib.sha256(ref.read_bytes()).hexdigest()]
    assert tool["main"](args) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"
    new.write_text("null")
    assert tool["main"](args) == 2
    new.write_text(json.dumps(cell(candidate=True)))
    ref.write_text(ref.read_text() + " ")
    assert tool["main"](args) == 2
    for bad in ['{"x":1,"x":2}', '[]', '{']:
        ref.write_text(bad)
        assert tool["main"]([str(ref)]) == 2
