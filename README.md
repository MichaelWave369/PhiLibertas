# ΦLibertas · Operation First Proof

A local-first reference protocol for recording what a computational collaborator claims, what evidence supports it, what an independent verifier observed, and what an operator has authorized. A collaborator can disagree, abstain, or revise a claim without acquiring permission to act. These are observable software behaviors, not evidence of consciousness or free will.

**Current scope: R00, constitution and verification foundation.** No runtime, network adapter, authorization gate, formal proof, or external integration has been implemented at this rung.

## Check the foundation

From a checkout, run `python -m unittest discover -s tests -v` with Python 3.11 or newer. No third-party dependencies, accounts, or network access are needed. These tests check the foundation's machine-readable inventory and coverage declarations, not the future protocol.

- [Architecture and threat model](docs/architecture.md)
- [Constitution and invariant criteria](docs/constitution.md)
- [Rung gates and reproducibility](docs/verification.md)
- [Machine-readable coverage matrix](spec/first-proof.json)

MIT licensed; see [LICENSE](LICENSE).
