from __future__ import annotations

from pathlib import Path
import os
import shutil
import subprocess
import sys
import types

import pytest

from scripts.reset_macos_dev_authority import reset
import scripts.reset_macos_dev_authority as reset_module


def test_macos_source_launcher_has_an_explicit_non_product_authority() -> None:
    launcher = (Path(__file__).resolve().parents[1] / "run.sh").read_text(encoding="utf-8")

    assert "SentriFace-Dev" in launcher
    assert "SENTRIFACE_DEV_DATA_DIR" in launcher
    assert 'PRODUCTION_DATA_DIR="$HOME/Library/Application Support/SentriFace"' in launcher
    assert "Refusing to use the installed-product data directory" in launcher
    assert '--data-dir "$DEV_DATA_DIR"' in launcher
    assert "--runtime dev" in launcher
    assert "--runtime onnx --allow-unpackaged-source-onnx" in launcher


def test_source_launcher_bootstraps_only_when_needed_and_has_safe_reset() -> None:
    launcher = (Path(__file__).resolve().parents[1] / "run.sh").read_text(encoding="utf-8")

    assert "for candidate in python3.12 python3; do" in launcher
    assert "python3.11" not in launcher
    assert ".sentriface-dependencies.sha256" in launcher
    assert 'pip install -c requirements-release.lock -e ".[test]"' in launcher
    assert "Type RESET-DEV to continue" in launcher
    assert "reset is available only for the default SentriFace-Dev data directory" in launcher
    assert 'DEFAULT_DEV_DATA_DIR="$HOME/Library/Application Support/SentriFace-Dev"' in launcher
    assert '"$DEV_DATA_DIR:A" != "$DEFAULT_DEV_DATA_DIR:A"' in launcher
    assert 'reset_macos_dev_authority.py" "$DEV_DATA_DIR"' in launcher



def test_source_launcher_refuses_linux_installed_product_directory(tmp_path) -> None:
    launcher_path = Path(__file__).resolve().parents[1] / "run.sh"
    launcher = launcher_path.read_text(encoding="utf-8")
    assert 'LINUX_PRODUCTION_DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/sentriface"' in launcher

    zsh = shutil.which("zsh")
    if os.name == "nt" or zsh is None:
        pytest.skip("launcher execution requires zsh")
    data_home = tmp_path / "share"
    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "XDG_DATA_HOME": str(data_home),
        "SENTRIFACE_DEV_DATA_DIR": str(data_home / "sentriface"),
    }
    result = subprocess.run([zsh, str(launcher_path), "help"], env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
    assert "Refusing to use the installed-product data directory" in result.stderr

@pytest.mark.skipif(os.name == "nt", reason="POSIX UID/ownership reset behavior")
def test_reset_removes_readonly_dev_bundle_and_only_dev_keys(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    support = tmp_path / "Library" / "Application Support"
    dev = support / "SentriFace-Dev"
    production = support / "SentriFace"
    bundle = dev / "models" / ".model-authority" / "bundle"
    bundle.mkdir(parents=True)
    (bundle / "model.onnx").write_bytes(b"model")
    (dev / "accounts.db").write_bytes(b"db")
    production.mkdir(parents=True)
    (production / "keep.db").write_bytes(b"production")
    (dev / "link-to-product").symlink_to(production, target_is_directory=True)
    (bundle / "model.onnx").chmod(0o444)
    bundle.chmod(0o555)
    deleted = []
    fake_keyring = types.ModuleType("keyring")
    fake_errors = types.ModuleType("keyring.errors")
    fake_errors.PasswordDeleteError = type("PasswordDeleteError", (Exception,), {})
    fake_keyring.delete_password = lambda service, account: deleted.append((service, account))
    monkeypatch.setitem(sys.modules, "keyring", fake_keyring)
    monkeypatch.setitem(sys.modules, "keyring.errors", fake_errors)

    reset(dev)
    assert not dev.exists()
    assert (production / "keep.db").read_bytes() == b"production"
    assert len(deleted) == 2
    assert all(account == deleted[0][1] for _, account in deleted)


def test_reset_refuses_other_authorities_and_symlink_root(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    support = tmp_path / "Library" / "Application Support"
    support.mkdir(parents=True)
    production = support / "SentriFace"
    production.mkdir()
    dev = support / "SentriFace-Dev"
    dev.symlink_to(production, target_is_directory=True)
    with pytest.raises(ValueError):
        reset(dev)
    with pytest.raises(ValueError):
        reset(production)
    assert production.exists()


def test_reset_refuses_symlinked_parent(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    real_library = tmp_path / "real-library"
    (real_library / "Application Support" / "SentriFace-Dev").mkdir(parents=True)
    (tmp_path / "Library").symlink_to(real_library, target_is_directory=True)
    with pytest.raises(ValueError):
        reset(tmp_path / "Library" / "Application Support" / "SentriFace-Dev")
    assert (real_library / "Application Support" / "SentriFace-Dev").exists()


@pytest.mark.skipif(os.name == "nt", reason="POSIX UID/ownership reset behavior")
def test_reset_keeps_database_key_if_file_removal_fails(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    dev = tmp_path / "Library" / "Application Support" / "SentriFace-Dev"
    dev.mkdir(parents=True)
    (dev / "sentriface.db").write_bytes(b"encrypted database")
    deleted = []
    fake_keyring = types.ModuleType("keyring")
    fake_errors = types.ModuleType("keyring.errors")
    fake_errors.PasswordDeleteError = type("PasswordDeleteError", (Exception,), {})
    fake_keyring.delete_password = lambda *args: deleted.append(args)
    monkeypatch.setitem(sys.modules, "keyring", fake_keyring)
    monkeypatch.setitem(sys.modules, "keyring.errors", fake_errors)
    monkeypatch.setattr(reset_module.shutil, "rmtree", lambda path: (_ for _ in ()).throw(OSError("injected")))

    with pytest.raises(OSError, match="injected"):
        reset(dev)
    assert (dev / "sentriface.db").read_bytes() == b"encrypted database"
    assert deleted == []


def _fake_checkout(tmp_path: Path) -> tuple[Path, Path]:
    """Copy run.sh beside a recording Python so forwarding is tested without bootstrapping."""
    root = Path(__file__).resolve().parents[1]
    checkout = tmp_path / "checkout"
    (checkout / ".venv312" / "bin").mkdir(parents=True)
    for name in ("run.sh", "pyproject.toml", "requirements-release.lock"):
        shutil.copy2(root / name, checkout / name)
    record = tmp_path / "python-argv.txt"
    python = checkout / ".venv312" / "bin" / "python"
    python.write_text(
        "#!/bin/sh\n"
        '[ "$1" = "-c" ] && exit 0\n'
        'printf "%s\\n" "$@" >> "$SENTRIFACE_TEST_ARGV"\n'
        'printf "%s\\n" "--end--" >> "$SENTRIFACE_TEST_ARGV"\n',
        encoding="utf-8",
    )
    python.chmod(0o755)
    material = b"".join((checkout / name).read_bytes() for name in ("pyproject.toml", "requirements-release.lock"))
    (checkout / ".venv312" / ".sentriface-dependencies.sha256").write_text(
        __import__("hashlib").sha256(material).hexdigest() + "\n", encoding="utf-8",
    )
    return checkout, record


def _launch(tmp_path: Path, *arguments: str, data_dir: Path | None = None) -> tuple[subprocess.CompletedProcess, list[str]]:
    zsh = shutil.which("zsh")
    if os.name == "nt" or zsh is None or shutil.which("shasum") is None:
        pytest.skip("launcher execution requires zsh and shasum")
    checkout, record = _fake_checkout(tmp_path)
    env = {**os.environ, "HOME": str(tmp_path / "home"), "SENTRIFACE_TEST_ARGV": str(record)}
    env.pop("SENTRIFACE_DEV_DATA_DIR", None)
    if data_dir is not None:
        env["SENTRIFACE_DEV_DATA_DIR"] = str(data_dir)
    result = subprocess.run([zsh, str(checkout / "run.sh"), *arguments], env=env, capture_output=True, text=True, timeout=60)
    calls = record.read_text(encoding="utf-8").split("--end--\n")[:-1] if record.exists() else []
    return result, [call.splitlines() for call in calls]


@pytest.mark.parametrize("mode", ["dev", "onnx"])
@pytest.mark.parametrize("profile", ["civilian", "defence"])
def test_launcher_forwards_profile_with_custom_port_and_data_root(tmp_path, mode, profile) -> None:
    custom = tmp_path / "custom development root"
    result, calls = _launch(tmp_path, mode, "--port", "8790", "--profile", profile, data_dir=custom)
    assert result.returncode == 0, result.stderr
    assert len(calls) == 1, "the launcher must not reinstall dependencies"
    runtime = ["--runtime", "dev"] if mode == "dev" else ["--runtime", "onnx", "--allow-unpackaged-source-onnx"]
    assert calls[0] == ["-m", "sentriface.ui", *runtime, "--data-dir", str(custom),
                        "--development-profile", profile, "--port", "8790"]
    assert f"Development profile: {profile} (simulated;" in result.stdout
    assert f"Source-development data: {custom}" in result.stdout


@pytest.mark.parametrize("profile", ["civilian", "defence", None])
def test_desktop_mode_forwards_the_profile_to_the_desktop_launcher(tmp_path, profile) -> None:
    custom = tmp_path / "custom development root"
    selection = ("--profile", profile) if profile else ()
    result, calls = _launch(tmp_path, "desktop", *selection, data_dir=custom)
    assert result.returncode == 0, result.stderr
    assert len(calls) == 1
    assert calls[0][0].endswith("desktop_dev.py")
    expected = ["--data-dir", str(custom), *(("--development-profile", profile) if profile else ())]
    assert calls[0][1:] == expected
    assert ("Development profile: " + (f"{profile} (simulated;" if profile else "not selected")) in result.stdout


def test_launcher_without_profile_keeps_existing_arguments(tmp_path) -> None:
    result, calls = _launch(tmp_path, "dev", "--port", "8791")
    assert result.returncode == 0, result.stderr
    default = tmp_path / "home" / "Library" / "Application Support" / "SentriFace-Dev"
    assert calls == [["-m", "sentriface.ui", "--runtime", "dev", "--data-dir", str(default), "--port", "8791"]]
    assert "Development profile: not selected" in result.stdout

    result, calls = _launch(tmp_path / "bare")
    assert result.returncode == 0, result.stderr
    assert calls[0][:4] == ["-m", "sentriface.ui", "--runtime", "dev"]
    assert "--development-profile" not in calls[0]


def test_launcher_accepts_equals_form_and_normalizes_case(tmp_path) -> None:
    result, calls = _launch(tmp_path, "onnx", "--profile=Civilian")
    assert result.returncode == 0, result.stderr
    assert calls[0][-2:] == ["--development-profile", "civilian"]


@pytest.mark.parametrize(("arguments", "message"), [
    (("dev", "--profile", "defense"), "Unknown development profile: defense"),
    (("dev", "--profile=commercial"), "Unknown development profile: commercial"),
    (("onnx", "--profile"), "--profile requires civilian or defence"),
    (("dev", "--profile=",), "Unknown development profile: <empty>"),
    (("dev", "--profile", "civilian", "--profile", "defence"), "Specify --profile only once"),
    (("models", "--profile", "civilian"), "--profile applies only to dev, onnx and desktop"),
    (("reset", "--profile", "civilian"), "--profile applies only to dev, onnx and desktop"),
])
def test_launcher_rejects_invalid_profile_before_starting(tmp_path, arguments, message) -> None:
    result, calls = _launch(tmp_path, *arguments)
    assert result.returncode == 2
    assert message in result.stderr
    assert calls == []


def test_launcher_usage_documents_profile_selection(tmp_path) -> None:
    result, calls = _launch(tmp_path, "help")
    assert result.returncode == 0
    assert "--profile civilian|defence" in result.stdout
    assert "No licence is issued, activated or changed." in result.stdout
    assert calls == []
