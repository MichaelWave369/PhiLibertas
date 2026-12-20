# Knowledge Gear

Create a claim, attach typed evidence to an exact claim version, and revise against the latest version digest. Evidence and its link are one transaction; a new claim version and its correction event are one transaction. The link's subject is the claim-version digest prefixed with `claim-version:`; the digest includes claim ID and content. Evidence is not silently carried forward to a revision.

The R03 fixture records the claim that every prime is odd, odd examples, the challenge from 2, and a revised claim. At this rung `counterexample_submitted` describes an event, not an independently verified refutation. Trust and verdicts belong to R04. The raw journal is trusted local storage, not a substitute for these application invariants.
