"""Run next to the downloaded files and GitHub API responses (see README)."""
import hashlib,json,pathlib
def load(name):
    return json.loads(pathlib.Path(name).read_bytes())
def assets(repo):
    page=load(repo+'.json')
    assert page['prerelease'] and not page['draft'] and page['tag_name']=='v3.0.0'
    rows={x['name']:(x['size'],x['digest'].removeprefix('sha256:')) for x in page['assets']}
    assert len(page['assets'])==len(rows)==12
    return rows
rows=assets('sentri-face-edge')
assert rows==assets('sentriface-edge-installers')
manifest=load('release-manifest.json')
exe='SentriFaceEdge-3.0.0-Commercial-x64.exe'
assert rows[exe][1]=='6d6a172f3cb424419f6a73de71f6d9a255097c0e93e0d766c2322c1a8cd9c687'
assert rows['release-manifest.json'][1]=='c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b'
for x in manifest['assets']:
    assert rows[x['name']]==(x['size_bytes'],x['sha256'])
proof=load(exe+'.provenance.json')
assert proof['commit']==manifest['commit']=='461759dbd62420e599a00ce7f2e028488594ec3f'
downloaded={}
for f in [exe,exe+'.provenance.json','dependency-inventory.json','release-manifest.json']:
    data=pathlib.Path(f).read_bytes()
    checked=(len(data),hashlib.sha256(data).hexdigest())
    assert rows[f]==checked
    downloaded[f]=checked
print(json.dumps(dict(source=proof['commit'],dual_metadata=rows,downloaded=downloaded,provenance=proof),indent=2))
