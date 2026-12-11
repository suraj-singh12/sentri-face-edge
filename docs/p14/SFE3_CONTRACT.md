# SentriFace Edge licence contract, version 3

This is the normative contract for Edge #126 and the SentriFace License Manager. Verify locally against the existing Ed25519 trust registry. The issuer transfers a token to the operator, who installs it through an authorized local session. Edge needs no issuer connection.

## Envelope and claims

`SFE3.<payload>.<signature>` contains exactly three segments. Both data segments use canonical unpadded Base64url. The complete token is at most 16,384 bytes. Decode the signature to exactly 64 bytes. Verify it over the exact decoded payload bytes using the trusted Ed25519 public key selected by the signed key ID. The current production key identifier remains `prod-2026-01`.

The payload is an ASCII JSON object with exactly the ten fields below and no duplicate keys. The canonical encoding sorts the keys lexicographically, uses compact separators and escapes non-ASCII as Python `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=True)` does. All accepted values in this version are ASCII. Receivers compare the decoded bytes against canonical serialization.

| Field | Required value |
| --- | --- |
| `edition` | Descriptive ASCII label matching `^[a-z][a-z0-9_-]{0,31}$`. Manager continues to issue `commercial`. This label does not grant a capability or select an installer. |
| `expires_at` | JSON null for perpetual, otherwise a real UTC timestamp in `YYYY-MM-DDTHH:MM:SSZ` format strictly after `issued_at`. |
| `issued_at` | Real UTC timestamp in `YYYY-MM-DDTHH:MM:SSZ` format, set by the issuer at durable reservation time. |
| `key_id` | String identifying an existing trusted Ed25519 public key. |
| `license_id` | Canonical lowercase hyphenated UUID allocated once per issuance. |
| `license_type` | `perpetual`, `subscription` or `evaluation`. |
| `machine` | Windows fingerprint `SFE-MC-` followed by uppercase Base32 groups of 5, 5, 5, 5 and 4 characters, separated by hyphens. Match the local binding exactly. |
| `product` | Exact string `SentriFaceEdge`. |
| `profile` | `defence` or `civilian`. |
| `version` | JSON integer 3. |

Edge rejects future issue timestamps and restricts admission at or after the exact fixed-term expiry. It uses local UTC without an implicit grace period. Unsupported envelopes or versions, unexpected or missing fields, invalid types/terms, invalid signatures, unknown keys and machine mismatch grant no capabilities. Packaged Edge admits SFE3 only. Historic SFE2 tokens and issuance records remain intact in their existing custody. A previously installed SFE2 token requires an authorized SFE3 replacement.

Profiles govern only structured Person Rank and Country. Existing local account permissions and recovery rules still apply. Full encrypted backups retain stored data. Production trust material is independent of the test fixture trust root and of Commercial/Research model packaging.

## Operational limits

Replacement and renewal create new IDs and an issuer ledger relationship. An earlier token can still work on a compatible offline installation while valid. A disconnected client cannot enforce remote revocation, exclusive transfer, fleet concurrency or rollback-proof expiry. Return a token to a requester only after an authorized durable issuance commit.

The companion implementation uses this same specification and disposable conformance key. Production keys or customer tokens are outside fixture scope.
