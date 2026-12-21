"""Offline rehearsals. All external operations use fixtures."""
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
import urllib.error
from unittest.mock import Mock, call, patch

from scripts import release_cut as cut

ERROR = cut.pipeline.ReleaseError
SHA = "f" * 40
BASE = "b" * 40
VERSION = "4.0.0"
PIN = {"version": VERSION, "sha256": "a" * 64}


class Response(io.BytesIO):
    status = 200


class ReleaseCut(unittest.TestCase):
    def test_version_only(self):
        with patch.object(cut.pipeline, "configured_version", return_value="2.0.0"):
            self.assertEqual(cut.version_edit('# keep\nAPP_VERSION = "2.0.0"\n', VERSION),
                             '# keep\nAPP_VERSION = "4.0.0"\n')
            with self.assertRaises(ERROR):
                cut.version_edit("other", VERSION)

    def test_slots(self):
        asset = b"sample"
        items = [{"name": name, "size_bytes": len(asset), "sha256": hashlib.sha256(asset).hexdigest()}
                 for name in cut.pipeline.commercial_assets(VERSION)[:-1]]
        data = json.dumps({"version": VERSION, "product": "edge", "assets": items}).encode()
        pin = dict(PIN, sha256=hashlib.sha256(data).hexdigest())

        def read(url):
            if "/previous/" in url:
                raise urllib.error.HTTPError(url, 404, "", {}, None)
            return Response(data if url.endswith(cut.MANIFEST) else asset)

        with patch.object(cut, "request", side_effect=read) as get:
            cut.verify_slots({"latest": pin})
            self.assertEqual(get.call_count, 13)
            asset = b"badbad"
            with self.assertRaises(ERROR):
                cut.verify_slots({"latest": pin})

    def test_restore_previous_on_corruption(self):
        with patch.object(cut, "active", side_effect=["old", "new", "new", "old"]), \
             patch.object(cut, "deploy") as deploy, \
             patch.object(cut, "verify_slots", side_effect=[ERROR("bad digest"), None]) as verify:
            with self.assertRaisesRegex(ERROR, "bad digest"):
                cut.activate("old", {}, "new", {"latest": PIN})
            self.assertEqual(deploy.call_args_list, [call("new"), call("old")])
            verify.assert_called_with({})

    def test_concurrent_change_stops(self):
        with patch.object(cut, "active", return_value="other"), patch.object(cut, "deploy") as deploy:
            with self.assertRaises(ERROR):
                cut.activate("old", {}, "new", {"latest": PIN})
            deploy.assert_not_called()

    def test_existing_dispatch_is_reused(self):
        result = {"total_count": 1, "workflow_runs": [
            {"status": "completed", "conclusion": "success", "html_url": "existing"}]}
        with patch.object(cut, "gh", return_value=result) as gh:
            self.assertEqual(cut.publish("release-" + VERSION, SHA, "42", PIN["sha256"], "d" * 64), "existing")
            self.assertTrue(all(len(c.args) == 1 for c in gh.call_args_list))

    def test_draft_to_publication_to_activation(self):
        prior = {"latest": {"version": "3.2.0", "sha256": "e" * 64}}
        proof = dict(installed={"edge": "pass", "flex": "pass"}, flex_manifest_sha256="d" * 64,
                     commit=SHA, run="42", evidence="private record", prior=prior,
                     publication_approved=True, customer_approved=True, manifest_sha256=PIN["sha256"],
                     retain_latest_as_previous=True)
        owner = {"draft": True, "assets": [{"name": cut.MANIFEST, "digest": "sha256:" + "d" * 64}]}
        mocks = {key: Mock() for key in ("release_guard", "ci", "active", "bindings", "verify_slots",
                                         "publish", "upload", "activate", "verify_previous")}
        mocks["ci"].return_value = "42"
        mocks["bindings"].return_value = prior
        mocks["publish"].return_value = "publication"
        with patch.multiple(cut, **mocks), \
             patch.multiple(cut.pipeline, publication_checkpoint=Mock(), require_reviewed_manifest=Mock(),
                            verify_distribution_privacy=Mock(), recover_commercial=Mock(return_value={}),
                            verify_publication_metadata=Mock(), preserve_provenance=Mock(),
                            find_release=Mock(side_effect=[owner, {"draft": True}, owner,
                                                           {"draft": False}, owner, {"draft": False}])):
            with self.assertRaises(ERROR):
                cut.finish(BASE, VERSION, SHA, None, dict(proof, installed="pending"))
            with self.assertRaises(ERROR):
                cut.finish(BASE, VERSION, SHA, None, dict(proof, installed={"edge": "pass"}))
            legacy = {"latest": dict(prior["latest"], version="3.1.0")}
            mocks["bindings"].return_value = legacy
            with self.assertRaisesRegex(ERROR, "Historical release"):
                cut.finish(BASE, VERSION, SHA, None, dict(proof, prior=legacy))
            mocks["bindings"].return_value = prior
            mocks["publish"].assert_not_called()
            cut.finish(BASE, VERSION, SHA, None, proof)
            mocks["verify_previous"].assert_called_once_with(None, prior["latest"])
            pins = {"latest": PIN, "previous": prior["latest"]}
            mocks["upload"].assert_called_once_with(pins)
            mocks["bindings"].return_value = {"latest": PIN}
            with self.assertRaisesRegex(ERROR, "Unexpected live slots"):
                cut.finish(BASE, VERSION, SHA, None, proof)
            mocks["bindings"].return_value = pins
            with self.assertRaisesRegex(ERROR, "Unexpected live slots"):
                cut.finish(BASE, VERSION, SHA, None, dict(proof, retain_latest_as_previous=False))
            cut.finish(BASE, VERSION, SHA, None, proof)
            mocks["publish"].assert_called_once()
            mocks["activate"].assert_called_once()

    def test_branch_created_once_at_final_commit(self):
        api = {
            "branches/dev": {"commit": {"commit": {"tree": {"sha": BASE}}}},
            "git/matching-refs/heads/release-4.0.0": [], "git/matching-refs/tags/v4.0.0": [],
            "git/trees": {"sha": "updated"}, "git/commits": {
                "parents": [{"sha": BASE}], "tree": {"sha": "updated"}, "sha": SHA},
            "git/refs": {"object": {"sha": SHA}},
        }
        archive = Mock()
        archive.releases.return_value = []
        archive.tag_commit.return_value = None
        with patch.object(cut, "git", return_value=BASE), patch.object(cut, "main_guard"), \
             patch.object(cut, "gh", side_effect=lambda path, *args: api[path]) as gh, \
             patch.object(cut.Path, "read_text", return_value=VERSION):
            self.assertEqual(cut.create_branch(BASE, VERSION, archive), SHA)
            writes = [c.args for c in gh.call_args_list if len(c.args) > 1]
            self.assertEqual([p for p, _ in writes], ["git/trees", "git/commits", "git/refs"])
            self.assertEqual(writes[-1][1], {"ref": "refs/heads/release-4.0.0", "sha": SHA})
            self.assertEqual(writes[0][1]["tree"][0]["path"], cut.pipeline.VERSION_FILE)
            api["git/matching-refs/heads/release-4.0.0"] = [{"ref": "refs/heads/release-4.0.0"}]
            with self.assertRaises(ERROR):
                cut.create_branch(BASE, VERSION, archive)

    def test_no_split_or_missing_secret(self):
        with patch.object(cut, "cloud", return_value={"deployments": [{"versions": []}]}):
            with self.assertRaises(ERROR):
                cut.active()
        with patch.object(cut, "cloud", return_value={"resources": {"bindings": []}}):
            with self.assertRaises(ERROR):
                cut.bindings("worker")

    def test_previous_requires_paired_readback(self):
        with patch.multiple(cut.pipeline, find_release=Mock(return_value={"draft": False}),
                            read_marker=Mock(return_value={"commit": SHA}),
                            recover_commercial=Mock(side_effect=ERROR("missing owner archive"))):
            with self.assertRaisesRegex(ERROR, "missing owner archive"):
                cut.verify_previous(None, PIN)
            with self.assertRaisesRegex(ERROR, "Historical"):
                cut.verify_previous(None, dict(PIN, version="3.1.0"))

    def test_receipt_must_be_private_owner_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "receipt.json"
            receipt.write_text(json.dumps({"commit": SHA}))
            if not hasattr(os, "getuid"):
                with self.assertRaisesRegex(ERROR, "POSIX"):
                    cut.read_receipt(receipt)
                return
            receipt.chmod(0o644)
            with self.assertRaisesRegex(ERROR, "mode 600"):
                cut.read_receipt(receipt)
            receipt.chmod(0o600)
            self.assertEqual(cut.read_receipt(receipt, SHA)["commit"], SHA)
            with self.assertRaisesRegex(ERROR, "another build"):
                cut.read_receipt(receipt, BASE)
            with patch.object(cut.pipeline, "ROOT", Path(tmp).resolve()):
                with self.assertRaisesRegex(ERROR, "outside the checkout"):
                    cut.read_receipt(receipt)
            receipt.write_text(json.dumps({"commit": "short"}))
            with self.assertRaisesRegex(ERROR, "Invalid release SHA"):
                cut.read_receipt(receipt)
