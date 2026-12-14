# SentriFace Edge licensing and distribution

The public brand is **SentriFace**, the application name is **SentriFace Edge**
and the owner-designated licensor identifier is **`suraj-singh12`**. Windows
publisher metadata displays the brand and copyright metadata uses the identifier.
The legal contracting party is identified in the Commercial Order.

## Commercial software-only BYOM

The installer presents [the Commercial EULA](../EULA.txt). The
[proprietary notice](../LICENSE) identifies the scope of the proprietary rights.
The customer obtains its own model files and permissions for the intended
deployment. The EULA preserves statutory software exceptions and the independent
third-party rights described in [Third-Party Notices](../THIRD_PARTY_NOTICES.md).

**Open release gate — licensing party.** Before external release, the owner
must put the correct legal name and capacity of the person or entity trading as
`suraj-singh12` under the SentriFace brand in the Commercial Order template and
confirm that party owns the proprietary rights being licensed or has authority
to grant them. The written Order should identify the parties, software and rights
granted, authorized workstations, duration, territory and agreed consideration.
Have the rights holder or its authorized representative issue and sign the
licensing instrument where required. Keep the completed Order and any authority
record privately and record the approver, date and private evidence reference
under `licensor-legal-identity` in the
[release approval register](../packaging/compliance/approval-register.json).
[Indian Contract Act, 1872 §§10–11](https://www.indiacode.nic.in/handle/123456789/2187)
· [Copyright Act, 1957 §§19, 30 and 30A](https://www.indiacode.nic.in/handle/123456789/1367)

The installer requires affirmative acceptance in its interactive path. Electronic
form alone does not invalidate an agreement. The Order identifies the licensor
and scope of the grant, including for deployments run without an interactive
installer. Applicable software backup, study and interoperability exceptions,
consumer remedies and competent forums remain available under the EULA.
[Information Technology Act, 2000 §§5 and 10A](https://www.indiacode.nic.in/handle/123456789/13116)
· [Indian Contract Act, 1872 §28](https://www.indiacode.nic.in/handle/123456789/2187)
· [Copyright Act, 1957 §52(1)(aa)–(ad)](https://www.indiacode.nic.in/handle/123456789/1367)
· [Consumer Protection Act, 2019 §§2(46), 49(2) and 59(2)](https://www.indiacode.nic.in/handle/123456789/15256)
· [EU Software Directive arts. 5, 6 and 8](https://eur-lex.europa.eu/eli/dir/2009/24/oj/eng)
· [Rome I Regulation art. 6](https://eur-lex.europa.eu/eli/reg/2008/593/oj/eng)

The EULA assigns responsibility for the customer's processing while preserving
the duties each party has under applicable law. An offline deployment still
requires a lawful basis for biometric processing where applicable. In India,
the 2011 sensitive-data rules list biometric information, and the Digital Personal
Data Protection Act has a phased commencement. In the EU, when the GDPR applies,
using biometrics to uniquely identify a person generally requires an Article 6
basis and an Article 9 exception. Applicable use restrictions depend on the
deployment and jurisdiction.
[India's 2011 sensitive-data rules, rule 3](https://www.indiacode.nic.in/handle/123456789/1362/simple-search?query=The+Information+Technology+%28Reasonable+Security+Practices+and+Procedures+and+Sensitive+Personal+Data+or+Information%29+Rules%2C+2011.&searchradio=rules)
· [India's DPDP commencement notification, G.S.R. 843(E)](https://egazette.gov.in/WriteReadData/2025/267647.pdf)
· [GDPR arts. 4(14), 6 and 9](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)

## Third-party distribution conditions

- The owner confirmed Visual C++ runtime redistribution entitlement. The
  release record identifies the qualified DLLs. Microsoft's permission applies
  to files covered by the Distributable List, shipped unmodified with the
  program by a validly licensed user under the applicable license terms.
  The installer terms protect the bundled Microsoft files. Obtain express
  acceptance of those terms from external end users, including through the
  Order for unattended installations, and impose equivalent protections on
  any authorized distributor. The owner retains any duties under the Visual
  Studio license used for the build, including the indemnity in the 2022
  Enterprise and Professional terms where they apply.
  [Microsoft Visual Studio 2022 Distributable List](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution)
  · [Community terms §4](https://visualstudio.microsoft.com/license-terms/vs2022-ga-community/)
  · [Enterprise and Professional terms §4](https://visualstudio.microsoft.com/license-terms/vs2022-ga-proenterprise/)
- Include the full third-party notices and the matching source companion for
  each Commercial installer on both public download pages. Keep the DLL
  replacement instructions and the EULA's LGPL debugging permission. The
  existing release process checks the companion and records the package's
  license evidence for the actual binaries.
  [GNU LGPL v2.1 §§4 and 6](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html)
  · [Release process](RELEASE_PROCESS.md)
- Retain the pinned Inno Setup 7.1.1 license and required notices in the
  installer. Commercial use is permitted under that license, and a
  commercial purchase is optional.
  [Pinned Inno Setup license](../packaging/licenses/InnoSetup-7.1.1-license.txt)
  · [Publisher purchase FAQ](https://jrsoftware.org/inno-setup/purchase)

## Private Research model-permission gate

Only `suraj-singh12` may use the Research edition, solely for personal,
non-commercial research. The only installer channel is the owner-only private
`suraj-singh12/sentriface-edge-research-installers` repository. Do not grant
any third party access to the installer or the models. Keep model acquisition,
caches, packaging, qualification and asset storage within the authorized
private route.

InsightFace's v0.7 terms limit both manually and automatically downloaded
weights to non-commercial research. They give no express permission for the
current route of creating an installer containing the weights and storing it
on GitHub, which requires permissions for provider-side copying and storage.
The code's MIT license does not cover the weights. The two files are
`det_500m.onnx` from `buffalo_s.zip` and `w600k_r50.onnx` from
`buffalo_l.zip`. Their hashes and sources are pinned in the
[private register template](../packaging/release/research-installers/research-model-permissions.json).
[InsightFace v0.7 terms](https://github.com/deepinsight/insightface/blob/v0.7/python-package/README.md#license)
· [GitHub Terms of Service §§D–E](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)

**Minimum owner action.** Obtain or locate rights-holder terms or written
confirmation covering both exact files and the intended acts. Include download
and extraction on private runners, copying the weights into the installer,
private qualification, GitHub storage of the installer and any model-bearing
caches, and access and use by the owner for personal non-commercial research.
Ask InsightFace through its published licensing contact if the existing terms
are silent. One permission record may cover both files. Keep it in private
release records and confirm the repository and its assets are owner-only.
[InsightFace licensing contacts](https://github.com/deepinsight/insightface#license)

Then record `status: "approved"`, `permitted_uses:
["owner-internal-research-qualification"]`, `approved_by`, `approved_on`
(YYYY-MM-DD) and the private evidence reference for each matching hash in the
private `research-model-permissions.json`. Keep entries pending until that
evidence exists. The private workflow checks them before acquisition. Private Research publication requires genuine model-dependent qualification.
Commercial engineering and publication use their own BYOM, legal and compliance
gates under the [release process](RELEASE_PROCESS.md).
