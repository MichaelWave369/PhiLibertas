# SQLite journal

Run `python -m unittest discover -s tests -v`. Python 3.11+ with SQLite 3.37+ is required (STRICT tables). Use `Journal(path)` as a context manager. Input records use PhiIR v1. Claims may advance only against the exact current digest. Other records are immutable. Evidence references resolve to immutable, existing evidence objects. Revise claims through the application layer when it is available; a raw journal append is not a qualification or permission decision.

A recognized legacy import fixture is a version-0 database consisting only of `legacy_records(body BLOB NOT NULL)` with one canonical or parseable PhiIR record per row. Migration is atomic: duplicate IDs, dangling references or invalid records leave the original schema unchanged. This is an explicit compatibility fixture, not a claim that other earlier databases can be migrated.

To back up, close writers and make an offline copy of the database, or use SQLite's backup API. Open the copy with `Journal` to recheck integrity before returning it to service. Keep the original untouched until verification. The journal rejects unknown schemas, accidental content corruption, missing guards and mismatched references on open. An independent copy or custody record is still needed to detect deletion, truncation or coherent replacement by a privileged writer. No transparent repair of corrupt data is attempted.
