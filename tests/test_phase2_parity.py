"""Synthetic review contract. No model weights or real identities required."""

import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from sentriface.api_server import _match_policy
from sentriface.components.linear_index import LinearFaceIndex
from sentriface.config import RuntimeConfig
from sentriface.engine import FaceEngine
from sentriface.models import (
    DetectedFace, FaceBox, MatchDecision, PendingAddition, PersonMatch, QualityReport, QualityStatus,
)
from sentriface.storage.sqlite_store import SQLiteIdentityStore
from test_browser_smoke import _image, _sign_up, expect, served_app  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa-evidence" / "phase2"))
from operating_points import Policy, Probe, decision, evaluate  # noqa: E402

CONSERVATIVE = Policy(.47, .52, .57, .21)
BASELINE = Policy(.40, .50, .60)
ORIGINAL = Policy(.65, .80, 1.)
DUPLICATE = .9999


def configured(config, point):
    return replace(config, possible_confidence=point.possible, medium_confidence=point.likely,
                   high_confidence=point.strong)


@pytest.mark.parametrize("point", [CONSERVATIVE, BASELINE, ORIGINAL])
@pytest.mark.parametrize("direction", [-1, 0, 1])
def test_adjacent_scores(point, direction):
    engine = FaceEngine(configured(RuntimeConfig(), point), None, None, None, None)
    assert engine._decide([]) == MatchDecision.UNKNOWN
    for cut in (point.possible, point.likely, point.strong, DUPLICATE):
        score = math.nextafter(cut, math.copysign(math.inf, direction)) if direction else cut
        expected = ("duplicate" if score >= DUPLICATE else "strong" if score >= point.strong
                    else "likely" if score >= point.likely else "possible" if score >= point.possible else "unknown")
        match = PersonMatch("a", score, (), 1)
        assert _match_policy(engine, score)["classification"] == expected
        assert engine._decide([match]).value == (
            "strong" if score >= point.strong else "ambiguous" if score >= point.likely else "unknown"
        )
        assert decision(Probe("a", True, 1, score, .3), point) == ("reject" if expected == "unknown" else expected)


@pytest.mark.parametrize(("gap", "expected"), [
    (None, "defer"), (0., "defer"), (.001, "defer"), (math.nextafter(.21, 0), "defer"),
    (.21, "strong"), (math.nextafter(.21, 1), "strong"),
])
def test_gap_uses_computed_unrounded_difference(gap, expected):
    probe = Probe("outside", False, None, .6, gap)
    assert decision(probe, CONSERVATIVE) == expected
    assert decision(probe, BASELINE) == "strong"
    assert decision(replace(probe, best=.46), CONSERVATIVE) == "reject"
    assert decision(replace(probe, best=1.), CONSERVATIVE) == ("defer" if expected == "defer" else "duplicate")
    result = evaluate([probe, Probe("known", True, 2, .6, .3), Probe("miss", False)], CONSERVATIVE)
    assert result["counts"]["wrong_known"] == 1
    assert result["counts"]["review"] == 2
    assert result["counts"]["unknown_unscored"] == 1
    assert result["fpir"]["errors"] == int(expected == "strong")


@pytest.mark.parametrize("action", ["confirm", "correct", "cancel"])
def test_distinct_runner_and_only_final_choice_survives_restart(tmp_path, action):
    key = os.urandom(32)

    def reopen():
        db = SQLiteIdentityStore(tmp_path / "review.db", 2, database_key=key)
        db.initialize()
        return db

    store = reopen()
    a, b = [store.create_person(name).person_id for name in ("First", "Second")]
    for owner, score in [(a, .72), (a, .71), (b, .70)]:
        store.add_embedding(owner, (score, math.sqrt(1 - score**2)), 1.)
    engine = FaceEngine(configured(RuntimeConfig(embedding_dim=2), CONSERVATIVE),
                        None, None, LinearFaceIndex(), store)
    engine._rebuild_index()
    matches = engine._search_unique_people((1., 0.))
    assert [(m.person_id, m.embeddings_matched) for m in matches] == [(a, 2), (b, 1)]
    assert matches[0].score - matches[1].score == pytest.approx(.02, abs=1e-7)
    assert engine._decide(matches) == MatchDecision.STRONG
    media = str(tmp_path / "synthetic.jpg")
    store.save_pending_addition(PendingAddition(
        pending_id="pending", source_image=media, face=DetectedFace(FaceBox(1, 2, 10, 12, .99), .9),
        vector=(1., 0.), matches=matches, decision=engine._decide(matches),
        quality=QualityReport(QualityStatus.GOOD, .9),
    ))
    store.create_photo_review("r", "synthetic.jpg", [{
        "face_id": "f", "staged_face_type": "PENDING_ADDITION", "staged_face_id": "pending",
    }], media_path=media)
    chosen = b if action == "correct" else a
    store.set_photo_review_face_decision("r", "f", "ACCEPT_EXISTING_PERSON", person_id=chosen)
    assert not any(store.list_observations_for_person(x) for x in (a, b))
    assert len(store.list_embeddings()) == 3
    if action == "cancel":
        store.cancel_photo_review("r")
    else:
        store.complete_photo_review("r", "final")
    engine.close()
    db = reopen()
    assert db.get_photo_review("r").status == ("CANCELLED" if action == "cancel" else "COMPLETED")
    assert len(db.list_embeddings()) == (3 if action == "cancel" else 4)
    for owner in (a, b):
        assert len(db.list_observations_for_person(owner)) == int(action != "cancel" and owner == chosen)



@pytest.mark.skipif(not os.getenv("SENTRIFACE_BROWSER_SMOKE"), reason="Opt-in browser")
def test_check_photo_primary_suggestion_and_browse(served_app, monkeypatch):  # noqa: F811
    page, errors, root, server = served_app
    _sign_up(page)
    engine = server.engine
    monkeypatch.setattr(engine, "config", configured(engine.config, CONSERVATIVE))
    people = [engine.store.create_person(name).person_id for name in ("First", "Second")]
    for i, (score, second, primary) in enumerate([
        (.469, .1, False), (.47, .1, False), (.52, None, True), (.57, .57, True), (.9999, .91, True),
    ]):
        matches = [PersonMatch(owner, value, (), 1) for owner, value in zip(people, (score, second))
                   if value is not None]
        monkeypatch.setattr(engine, "_search_unique_people", lambda *args, **kwargs: matches)
        with page.expect_response(lambda response: response.url.endswith("/api/recognize")) as response:
            page.locator("input[type=file]").first.set_input_files(_image(root / f"case{i}.png", i))
        face, = response.value.json()["faces"]
        assert face["matches"][0]["is_known"] == (score >= .47)
        panel = page.get_by_role("region", name="Recognition results")
        expect(panel.locator(".review-compare figcaption").last).to_have_text("First" if primary else "No suggestion")
        if not primary:
            expect(panel.get_by_role("heading", name="Possible matches")).to_be_visible()
            expect(panel.locator(".review-candidate").first).to_contain_text("First")
        page.get_by_role("button", name="Check another photo").click()
    assert not errors
    assert not engine.store.list_embeddings()
