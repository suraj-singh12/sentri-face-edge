"""FFmpeg corresponding source for the experimental desktop package (#236 W3, #251)."""
from __future__ import annotations

import base64
import importlib
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
builder = importlib.import_module("build_desktop_corresponding_source")

REVISION = "0123456789abcdef0123456789abcdef01234567"
DEPS = ("deps = {\n  'src/third_party/ffmpeg':\n    Var('chromium_git') + '/chromium/third_party/ffmpeg.git' + '@' + "
        f"'{REVISION}',\n}}\n")


def test_the_revision_comes_from_exactly_one_deps_entry():
    assert builder.ffmpeg_revision(DEPS) == REVISION
    with pytest.raises(SystemExit):
        builder.ffmpeg_revision("deps = {}")
    with pytest.raises(SystemExit):
        builder.ffmpeg_revision(DEPS + DEPS.replace(REVISION, "f" * 40))


def test_the_companion_binds_source_patches_args_and_the_shipped_dll(tmp_path, monkeypatch):
    pin = json.loads(builder.RUNTIME.read_text(encoding="utf-8"))
    files = {
        "build/args/ffmpeg.gn": 'ffmpeg_branding = "Chromium"\nproprietary_codecs = false\nis_component_ffmpeg = true\n',
        "patches/ffmpeg/.patches": "a.patch\nb.patch\n",
    }

    def download(url, destination, **_):
        destination.parent.mkdir(parents=True, exist_ok=True)
        if "DEPS" in url:
            destination.write_bytes(base64.b64encode(DEPS.encode()))
            return
        relative = url.split(f"v{pin['electron']}/", 1)[1]
        destination.write_text(files.get(relative, f"content of {relative}\n"), encoding="utf-8")

    def source(revision, cache):
        archive = cache / f"chromium-third_party-ffmpeg-{revision}.tar.gz"
        archive.write_bytes(b"source")
        return archive, "t" * 40

    monkeypatch.setattr(builder, "fetch_source", source)
    monkeypatch.setattr(builder.lgpl, "build_companion_source_package", lambda **kw: {
        "bundle_filename": "service.zip", "bundle_sha256": "s" * 64, "bundle_size_bytes": 1})
    manifest = builder.build(tmp_path, tmp_path / "out", tmp_path / "cache", "2.0.0", None, download=download)
    ffmpeg = manifest["ffmpeg_companion"]
    assert ffmpeg["ffmpeg_revision"] == REVISION and ffmpeg["patches"] == ["a.patch", "b.patch"]
    assert ffmpeg["shipped_dll_sha256"] == pin["ffmpeg"]["library"]["win32-x64"]
    assert manifest["legal_clearance_claimed"] is False
    with zipfile.ZipFile(tmp_path / "out" / ffmpeg["bundle_filename"]) as bundle:
        names = set(bundle.namelist())
        readme = bundle.read("README.md").decode()
    assert {"README.md", "SHA256SUMS.txt", "chromium-DEPS", f"sources/chromium-third_party-ffmpeg-{REVISION}.tar.gz",
            "electron/patches/ffmpeg/a.patch", "electron/patches/ffmpeg/b.patch", "electron/build/args/ffmpeg.gn"} <= names
    for text in (REVISION, "proprietary_codecs = false", "Replacing the library", "electron:electron_ffmpeg_zip",
                 pin["ffmpeg"]["library"]["win32-x64"]):
        assert text in readme


def test_a_changed_electron_build_configuration_stops_the_build(tmp_path, monkeypatch):
    def download(url, destination, **_):
        destination.parent.mkdir(parents=True, exist_ok=True)
        if "DEPS" in url:
            destination.write_bytes(base64.b64encode(DEPS.encode()))
        elif url.endswith(".patches"):
            destination.write_text("", encoding="utf-8")
        else:
            destination.write_text('ffmpeg_branding = "Chrome"\nproprietary_codecs = true\n', encoding="utf-8")

    monkeypatch.setattr(builder, "fetch_source", lambda revision, cache: ((cache / "s.tar.gz"), "t" * 40))
    monkeypatch.setattr(builder.lgpl, "build_companion_source_package", lambda **kw: {})
    with pytest.raises(SystemExit):
        builder.build(tmp_path, tmp_path / "out", tmp_path / "cache", "2.0.0", None, download=download)
