"""Phase 2 reset scope must not change the source-development refusal (#177)."""
from pathlib import Path

import pytest

import scripts.reset_macos_dev_authority as reset_module


def test_default_reset_keeps_exact_default_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    other = tmp_path / "other"
    other.mkdir()
    with pytest.raises(ValueError, match="exact default SentriFace-Dev authority"):
        reset_module.reset(other)
    assert other.is_dir()


def _checkout(tmp_path, monkeypatch, *, marker):
    checkout = tmp_path / "checkout"
    (checkout / ".git").mkdir(parents=True)
    (checkout / "scripts").mkdir()
    parent = checkout / "data" / "phase2"
    (parent / "library").mkdir(parents=True)
    if marker:
        (parent / ".sentriface-phase2").write_text("phase2", encoding="utf-8")
    monkeypatch.setattr(reset_module, "__file__", str(checkout / "scripts" / "reset_macos_dev_authority.py"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    return parent


def test_phase2_reset_refuses_other_paths_with_its_own_message(tmp_path, monkeypatch):
    parent = _checkout(tmp_path, monkeypatch, marker=True)
    other = tmp_path / "other"
    other.mkdir()
    with pytest.raises(ValueError, match="checkout's Phase 2 library"):
        reset_module.reset(other, phase2=True)
    assert other.is_dir() and (parent / "library").is_dir()
    assert (parent / ".sentriface-phase2").is_file()


def test_phase2_reset_requires_the_launcher_marker(tmp_path, monkeypatch):
    parent = _checkout(tmp_path, monkeypatch, marker=False)
    with pytest.raises(ValueError, match="launcher-initialized Phase 2 checkout"):
        reset_module.reset(parent / "library", phase2=True)
    assert (parent / "library").is_dir()
