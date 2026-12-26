# SentriFace Edge licensing and distribution

The public brand is **SentriFace**, the application name is **SentriFace Edge**
and the legal licensor is **Suraj Singh**. Starting with the 3.1.0 pilot,
Windows publisher and copyright metadata identify Suraj Singh.
[Product overview](PROJECT_OVERVIEW.md#the-project-in-one-paragraph) · [Release availability](RELEASES.md)

## Commercial software-only BYOM

The installer presents [the Commercial EULA](../EULA.txt). The
[proprietary notice](../LICENSE) identifies the scope of the proprietary rights.
The customer obtains its own model files and permissions for the intended
deployment. The EULA preserves statutory software exceptions and the independent
third-party rights described in [Third-Party Notices](../THIRD_PARTY_NOTICES.md).

**Licensing party.** The owner confirmed the licensor's legal identity and
authority in the private Commercial Order record. The public approval register
stores the approver, date and opaque record reference. A customer Order should
identify the parties, software and rights
granted, authorized workstations, duration, territory and agreed consideration.
Have the rights holder or its authorized representative issue and sign the
licensing instrument where required. Keep the completed Order and any authority
record privately and retain the approval and evidence reference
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

## Offline activation

To use the installed Windows application, obtain a software licence for the target computer. An administrator can copy the **Machine ID** for the supplier, paste the complete issued licence into **Offline license** and choose **Activate**. The installed application checks it locally. Keep the issued licence private. The supplier’s software licence and your [model permissions](../models/MODELS.md) cover different rights. The source-development `--profile` option is not a licence and is refused by installed builds ([development profiles](DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles)).

Check [customer availability](RELEASES.md) before obtaining an installer. Each approved download must include the applicable terms, notices and matching source companion.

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
  each Commercial installer on each approved branded download route. Keep the DLL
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

## Historical Research distribution

Research distribution is retired. Commercial is model-free BYOM.
Its software licence and the operator's local model permissions are separate.
Existing local model files can be retained and used where their terms permit
that use. Retain the original model attribution, calibration and usage records.

[InsightFace v0.7 terms](https://github.com/deepinsight/insightface/blob/v0.7/python-package/README.md#license)
· [Commercial release process](RELEASE_PROCESS.md)
