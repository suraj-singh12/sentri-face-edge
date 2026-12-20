"""Local-only storage round trip with real, nonpublishable rehearsal assets."""
from pathlib import Path
import sys
import tempfile
from test_release_pipeline import FakeGitHub, ORIGIN
from scripts import release_pipeline as pipeline

github = FakeGitHub()
manifests = []
for edition, assets, private in (("edge", *sys.argv[1:3]), ("flex", *sys.argv[3:5])):
    folder = Path(assets)
    manifest = pipeline.read_json(folder / "release-manifest.json")
    assert manifest["product"] == edition
    version = manifest["version"]
    commit = manifest["commit"]
    assert manifest["qualification"]["publishable"] is False
    inventory = pipeline.verify_commercial(folder, version, commit, rehearsal=True, edition=edition)
    pipeline.verify_distribution_privacy(folder, pipeline.commercial_assets(version, edition))
    pipeline.preserve_provenance(github, folder, version, commit, Path(private))
    draft = github.create_draft(ORIGIN, edition, edition, commit, None)
    for filename in inventory:
        github.upload(ORIGIN, draft, filename, folder / filename)
    with tempfile.TemporaryDirectory() as restored:
        for asset in draft["assets"]:
            (Path(restored) / asset["name"]).write_bytes(github.download(ORIGIN, asset))
        assert pipeline.verify_commercial(Path(restored), version, commit, rehearsal=True, edition=edition) == inventory
        pipeline.preserve_provenance(github, Path(restored), version, commit)
    print(edition, version, commit, len(inventory), "assets and checkout read back", inventory["release-manifest.json"])
    manifests.append(manifest)
edge, flex = manifests
for field in ("version", "commit"):
    assert edge[field] == flex[field]
assert edge["qualification"]["payload"][pipeline.release_payload.APP] != flex["qualification"]["payload"][pipeline.release_payload.APP]
assert not github.published_order
print("Rehearsal-only inventory comparison PASS")
