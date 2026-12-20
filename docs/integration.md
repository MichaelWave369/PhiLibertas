# Integration contract v1

This repository publishes eleven local preview profiles. None is connected or deployed. The machine-readable [registry](../spec/interop-profiles-v1.json) declares allowed PhiIR record kinds. Each system may present candidate records through its matching profile; the receiver must validate the exact profile and recompute digests while labeling all provenance and verdict assertions untrusted.

| Profile | Intended data boundary |
| --- | --- |
| SuperPhiVessel | Claims, disagreement and review evidence; never action. |
| PhiMadaPrime | Version-specific review and corrections; no assignment or dispatch. |
| PhiStream | Measurement and verifier reports only; no worker admission. |
| PhiLemma | Claims, proof evidence and check outcomes; verifier trust configured separately. |
| PhiInfinitum | Research claims, dissent and versioned corrections. |
| PhiGenesis | Proposed claims and typed links, not truth assertions. |
| Altermath | Declared claims, relationships and verification reports. |
| PhiField | Attributed measurement records and validation reports. |
| PhiEquivalence | Candidate relationships and recomputable equivalence verdicts. |
| Browsallax | Source observations and candidate interaction receipts. Page-readable is not interaction-proven. |
| Guardian | Read-only verdict and observer receipts, never a grant. |

Use `make_bundle(profile, explicitly_selected_records)` and `preview_bundle(bytes, expected_profile=profile)`. Wire format: canonical UTF-8 JSON, top-level `schema` (`philibertas.interop.v1`), exact `profile` string and ordered `entries` of `{digest, record}`. Max 32 records and 1 MiB. Reject unknown fields, duplicate keys or records, incompatible versions, wrong profile, disallowed record kinds and digest drift. The returned value is inspected data, not an approved journal mutation or command. More than a preview requires a separately authorized and versioned integration. Review selected data for privacy before sharing; this library has no transport or publishing code.
