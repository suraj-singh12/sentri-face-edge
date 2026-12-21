"""Standalone report rendering. Standard library only."""

import json
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
import archive_audit  # noqa: E402
import followup_report as report  # noqa: E402


def test_charts_escape_labels_and_mark_untested_stages():
    svg = report.funnel_svg("<title>", 10, [("A & B", 10, None), ("Range", 4, 7), ("Operator", None, None)])
    assert "&lt;title&gt;" in svg and "A &amp; B" in svg
    assert "4–7" in svg and "not tested" in svg and 'class="b0"' in svg
    bars = report.stacked_svg("t", [("x", [(3, "g", "ok"), (0, "r", "none")])])
    assert bars.count("<rect") == 3  # one bar plus two legend swatches
    assert report.frac(1, 4) == "1/4 (25.00%)" and report.boot(None) == "withheld"


@pytest.mark.skipif(not os.environ.get("SENTRIFACE_PHASE2_SUMMARY"),
                    reason="Set to the archived 2026-12-21-windows-consolidated/summary.json")
def test_report_is_self_contained_and_covers_every_required_section():
    audit = archive_audit.build(json.loads(Path(os.environ["SENTRIFACE_PHASE2_SUMMARY"]).read_bytes()))
    page = report.render(audit, "test-revision")
    assert "<script" not in page and "<link" not in page and "@import" not in page
    assert not re.search(r'(src|href)="(https?:)?//', page)
    sections = re.findall(r'<section id="([a-z-]+)"', page)
    assert sections == ["decision", "corrections", "data", "funnel", "enrollment", "detection", "recognition",
                        "end-to-end", "unknown", "ambiguity", "baseline", "performance", "platforms", "changes",
                        "uncertainty", "blockers", "reproduce"]
    for text in ("53", "90.8%–92.8%", "1/199", "2,995", "542", "WinError 3", "077ea1d5"):
        assert text in page, text
