# First Proof verification ledger

The following checks were observed while developing the baseline. The pull request column links to the check for the reviewed head. Counts are cumulative and may overlap. No per-rung test was skipped.

| Rung | PR | Local unittest | Hosted PR | Merged main push |
| --- | --- | --- | --- | --- |
| R00 | [#1](https://github.com/MichaelWave369/PhiLibertas/pull/1) | 3/3 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689611459) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689722073) |
| R01 | [#2](https://github.com/MichaelWave369/PhiLibertas/pull/2) | 7/7 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689766515) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689831322) |
| R02 | [#3](https://github.com/MichaelWave369/PhiLibertas/pull/3) | 13/13 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689862793) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689901052) |
| R03 | [#4](https://github.com/MichaelWave369/PhiLibertas/pull/4) | 16/16 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689927250) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50689974690) |
| R04 | [#5](https://github.com/MichaelWave369/PhiLibertas/pull/5) | 19/19 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690025407) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690059994) |
| R05 | [#6](https://github.com/MichaelWave369/PhiLibertas/pull/6) | 21/21 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690089145) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690141927) |
| R06 | [#7](https://github.com/MichaelWave369/PhiLibertas/pull/7) | 23/23 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690167055) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690225846) |
| R07 | [#8](https://github.com/MichaelWave369/PhiLibertas/pull/8) | 26/26 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690250382) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690298849) |
| R08 | [#9](https://github.com/MichaelWave369/PhiLibertas/pull/9) | 30/30 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690322012) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690393439) |
| R09 | [#10](https://github.com/MichaelWave369/PhiLibertas/pull/10) | 31/31 | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690433583) | [Passed](https://github.com/MichaelWave369/PhiLibertas/actions/runs/50690456689) |

Z3 4.13.3.0 locally returned `sat` then `unsat` for identity, authorization, revision, dependency and interaction. The finite dependency cross-check evaluated all 512 three-node directed graphs. See [formal reproduction](formal.md) for the model assumptions and the difference between the optional local SMT run and hosted CI.

R10 adds the deterministic CLI and the integration conformance tests. Run `python -m unittest discover -s tests -v` and `python -m philibertas demo` against the final checked-out commit. The demo is local and synthetic. No live remote response, integration deployment, external auth mechanism, hardware testing, or end-to-end refinement proof is claimed.

Pre-publication R10 failure retained: the inherited foundation README test required the literal R00-only note `No runtime`. After the local runtime was added, the final README and assertion were updated to require the specific local-only, no-live-integration and nonproduction boundaries. The link and license checks remain in place.
