"""Seal experimental desktop installers for one private recipient (#236 W3).

The source repository is public, so its CI artifacts are public. Installers are
therefore never uploaded as they are. When, and only when, a recipient public
key is supplied to a manually dispatched packaging run, this script encrypts the
installer, its checksum and its build manifest for that key:

    AES-256-GCM over an uncompressed tar of the files, with a random key that is
    wrapped with RSA-OAEP (SHA-256) for the recipient's RSA public key.

Only the holder of the matching private key, which never leaves the recipient's
private session, can open the result. The sealed file carries no plaintext
except its own header: file names, sizes and SHA-256 digests, which are already
public in the evidence records.

    seal   --recipient-key-b64 B64DER --file PATH [--file PATH ...] --out SEALED
    unseal --private-key PEM --sealed SEALED --out-dir DIR      (recipient side)
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import struct
import sys
import tarfile
from pathlib import Path

MAGIC = b"SFESEAL1"
MAX_HEADER = 1 << 20


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def seal(recipient_der: bytes, files: list[Path], out: Path) -> dict:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    public = serialization.load_der_public_key(recipient_der)
    if not isinstance(public, rsa.RSAPublicKey) or public.key_size < 3072:
        raise SystemExit("The recipient key must be an RSA public key of at least 3072 bits")
    buffer = io.BytesIO()
    listed = []
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for path in files:
            data = path.read_bytes()
            info = tarfile.TarInfo(path.name)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            archive.addfile(info, io.BytesIO(data))
            listed.append({"name": path.name, "size": len(data), "sha256": _sha256(data)})
    plaintext = buffer.getvalue()
    key, nonce = AESGCM.generate_key(bit_length=256), os.urandom(12)
    wrapped = public.encrypt(key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    fingerprint = _sha256(recipient_der)
    header = json.dumps({
        "format": "sentriface.sealed-delivery", "version": 1, "cipher": "AES-256-GCM", "wrap": "RSA-OAEP-SHA256",
        "recipient_sha256": fingerprint, "wrapped_key": base64.b64encode(wrapped).decode(),
        "nonce": base64.b64encode(nonce).decode(), "files": listed, "tar_sha256": _sha256(plaintext),
    }, sort_keys=True).encode()
    # The header is authenticated as associated data, so file names and digests cannot be swapped.
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, header)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as handle:
        handle.write(MAGIC + struct.pack(">I", len(header)) + header + ciphertext)
    return {"sealed": out.name, "sealed_sha256": _sha256(out.read_bytes()), "recipient_sha256": fingerprint, "files": listed}


def unseal(private_pem: bytes, sealed: Path, out_dir: Path) -> list[dict]:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    blob = sealed.read_bytes()
    if not blob.startswith(MAGIC):
        raise SystemExit("Not a sealed SentriFace delivery")
    (length,) = struct.unpack(">I", blob[len(MAGIC):len(MAGIC) + 4])
    if length > MAX_HEADER:
        raise SystemExit("Sealed header is too large")
    header_bytes = blob[len(MAGIC) + 4:len(MAGIC) + 4 + length]
    header = json.loads(header_bytes)
    private = serialization.load_pem_private_key(private_pem, password=None)
    key = private.decrypt(base64.b64decode(header["wrapped_key"]),
                          padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    plaintext = AESGCM(key).decrypt(base64.b64decode(header["nonce"]), blob[len(MAGIC) + 4 + length:], header_bytes)
    if _sha256(plaintext) != header["tar_sha256"]:
        raise SystemExit("Sealed content does not match its header")
    out_dir.mkdir(parents=True, exist_ok=True)
    expected = {item["name"]: item for item in header["files"]}
    written = []
    with tarfile.open(fileobj=io.BytesIO(plaintext), mode="r:") as archive:
        for member in archive.getmembers():
            if not member.isfile() or Path(member.name).name != member.name or member.name not in expected:
                raise SystemExit(f"Unexpected entry in sealed delivery: {member.name}")
            data = archive.extractfile(member).read()
            if _sha256(data) != expected[member.name]["sha256"]:
                raise SystemExit(f"Checksum mismatch for {member.name}")
            (out_dir / member.name).write_bytes(data)
            written.append(expected[member.name])
    if len(written) != len(expected):
        raise SystemExit("Sealed delivery is incomplete")
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("seal")
    s.add_argument("--recipient-key-b64", required=True)
    s.add_argument("--file", type=Path, action="append", required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--record", type=Path)
    u = sub.add_parser("unseal")
    u.add_argument("--private-key", type=Path, required=True)
    u.add_argument("--sealed", type=Path, required=True)
    u.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "seal":
        record = seal(base64.b64decode(args.recipient_key_b64.strip(), validate=True), args.file, args.out)
        if args.record:
            args.record.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"sealed": record["sealed"], "files": [f["name"] for f in record["files"]]}))
    else:
        for item in unseal(args.private_key.read_bytes(), args.sealed, args.out_dir):
            print(f"{item['sha256']}  {item['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
