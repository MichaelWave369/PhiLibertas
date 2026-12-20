# PhiIR v1

Eight typed record forms are defined in [the schema](../schemas/phiir-v1.schema.json). Run `python -m unittest discover -s tests -v` from the repository root. No dependency install is required. In Python use `philibertas.phiir.decode`, `canonical_bytes` and `content_digest`.

Canonical form is UTF-8 JSON with sorted keys, compact separators, no BOM/newline, and no Unicode normalization. Schema names and field names are ASCII. Lists retain their order. Invalid Unicode, duplicate JSON keys, unsupported schema versions, unknown fields, and ambiguous identifiers are rejected. The byte entry point has a 512 KiB wire cap; schema validity does not replace this transport cap.

The `id` is independent of the digest of the canonical bytes. A digest does not authenticate the issuer. An imported verification outcome, an observed label on a receipt, or a grant reference is only data at this layer. Trust decisions, referential checks, time/revocation, and mutation admission are separate gates.
