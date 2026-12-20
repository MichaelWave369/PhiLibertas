# ΦLibertas · Operation First Proof

A local-first reference protocol for recording what a computational collaborator claims, what evidence supports it, what an independent verifier observed, and what an operator has authorized. A collaborator can disagree, abstain, or revise a claim without acquiring permission to act. These are observable software behaviors, not evidence of consciousness or free will.

## Run locally

Clone this repository and run from its root directory with Python 3.11+ and SQLite 3.37+:

```sh
git clone https://github.com/MichaelWave369/PhiLibertas.git
cd PhiLibertas
python -m unittest discover -s tests -v
python -m philibertas demo
```

No package install, account, cloud inference or model is required. On Windows, use `py -3` in place of `python` if needed. The deterministic demo creates and removes only its own synthetic temporary databases. It covers mathematical revision, dependency invalidation, offline exchange and replay refusal, authority separation, and persistence and recovery.

## Read the evidence

- [Architecture and threat model](docs/architecture.md)
- [Constitution and invariant criteria](docs/constitution.md)
- [Rung gates and acceptance experiments](docs/verification.md)
- [Typed inquiry records](docs/phiir-v1.md) and [SQLite journal](docs/journal-v1.md)
- [Knowledge Gear](docs/knowledge-gear.md), [verification](docs/verification-runtime.md), [dissent](docs/dissent.md) and [dependency replay](docs/dependencies.md)
- [Guardian](docs/guardian.md) and [offline ΦHandshake](docs/handshake.md)
- [Verification ledger](docs/evidence.md)
- [Formal model reproduction](docs/formal.md)
- [Versioned integration profiles](docs/integration.md) and [machine-readable manifest](spec/interop-profiles-v1.json)

**Scope:** local reference and conformance only. The Guardian and witness are process-local, trust is not inferred from record structure, and no live service or ecosystem integration is enabled. This is not a production permission system, a live remote-authenticity protocol, or a general-purpose theorem prover.

MIT licensed; see [LICENSE](LICENSE).
