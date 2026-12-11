"""Open workstation browser form fields. These drafts never write identity data."""

import base64
import hmac
import json

from nacl.exceptions import CryptoError
from nacl.public import Box, PrivateKey, PublicKey

from sentriface.errors import InputValidationError


def _recipient(storage_key):
    return PrivateKey(hmac.digest(storage_key, b"sentriface/browser-form-recipient/v1", "sha256"))


def draft_public_key(storage_key):
    return base64.b64encode(bytes(_recipient(storage_key).public_key)).decode("ascii")


def open_draft_fields(storage_key, request):
    try:
        form, operation, boxes = (request[key] for key in ("form", "operation", "boxes"))
        if (set(request) != {"form", "operation", "boxes"} or form not in ("recognize", "queue")
                or not isinstance(operation, str) or not operation or not isinstance(boxes, dict)
                or not boxes or boxes.keys() - {"rank", "country"}):
            raise ValueError
        fields = {}
        recipient = _recipient(storage_key)
        for field, encoded in boxes.items():
            packed = base64.b64decode(encoded, validate=True)
            sender = PublicKey(packed[:PublicKey.SIZE])
            payload = json.loads(Box(recipient, sender).decrypt(packed[PublicKey.SIZE:]))
            if (not isinstance(payload, list) or len(payload) != 4
                    or payload[:3] != [form, operation, field] or not isinstance(payload[3], str)):
                raise ValueError
            fields[field] = payload[3]
        return fields
    except (CryptoError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        raise InputValidationError("Unable to read the saved form fields.", "invalid_form_draft") from exc
