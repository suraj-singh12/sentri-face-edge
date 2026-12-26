"""Sealed private delivery of experimental installers (#236 W3)."""
from __future__ import annotations

import base64
import importlib.util
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("seal", ROOT / "scripts" / "seal_desktop_delivery.py")
seal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seal)


def keys(bits=3072):
    private = rsa.generate_private_key(public_exponent=65537, key_size=bits)
    der = private.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    pem = private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return der, pem


def test_only_the_recipient_opens_the_delivery_and_every_byte_is_checked(tmp_path):
    der, pem = keys()
    files = []
    for name, data in (("Setup.exe", b"MZ" + bytes(range(256)) * 100), ("Setup.exe.sha256", b"abc  Setup.exe\n")):
        (tmp_path / name).write_bytes(data)
        files.append(tmp_path / name)
    record = seal.seal(der, files, tmp_path / "out" / "d.sealed")
    sealed = (tmp_path / "out" / "d.sealed").read_bytes()
    assert b"MZ\x00\x01\x02" not in sealed  # no plaintext installer bytes
    assert [item["name"] for item in record["files"]] == ["Setup.exe", "Setup.exe.sha256"]
    written = seal.unseal(pem, tmp_path / "out" / "d.sealed", tmp_path / "open")
    assert (tmp_path / "open" / "Setup.exe").read_bytes() == files[0].read_bytes() and len(written) == 2
    with pytest.raises(Exception):
        seal.unseal(keys()[1], tmp_path / "out" / "d.sealed", tmp_path / "other")
    tampered = bytearray(sealed)
    tampered[-5] ^= 1
    (tmp_path / "t.sealed").write_bytes(bytes(tampered))
    with pytest.raises(Exception):
        seal.unseal(pem, tmp_path / "t.sealed", tmp_path / "tampered")


def test_weak_recipient_keys_are_refused(tmp_path):
    (tmp_path / "f").write_bytes(b"x")
    with pytest.raises(SystemExit):
        seal.seal(keys(2048)[0], [tmp_path / "f"], tmp_path / "s")
    assert base64.b64encode(keys()[0])  # DER encodes for the dispatch input
