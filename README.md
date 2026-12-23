## Anh Khoa Doan Ngoc

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/calendar-dark.svg"><img src="assets/calendar-light.svg" align="right" width="400" alt="My GitHub contributions over the last year, updated daily"></picture>

Backend and systems engineering. I'm most interested in the part of a system
where correctness is provable — invariants, concurrency, data integrity — and in
putting the rules somewhere they cannot be bypassed rather than somewhere they
are merely followed.

PhD candidate at Auckland University of Technology (AUT), supervised by
Prof. Peter Chong, working on optimal charging and discharging for
vehicle-to-grid (V2G) electric-vehicle networks.

Previously: Master of IT, La Trobe University, Melbourne.

Homepage, with my free books, courses and papers: [dnakhoa.github.io](https://dnakhoa.github.io/)

<br clear="right">

### Selected work

| Project | What it is |
|---|---|
| **[obol-ledger](https://github.com/dnakhoa/obol-ledger)** | Double-entry accounting ledger whose rules are enforced by the database. TypeScript, Postgres, Next.js. [Live demo](https://obol-ledger.vercel.app) |
| **[agent-to-production](https://github.com/dnakhoa/agent-to-production)** | Course that takes one support agent to production, graded on what it did. Python. |
| **[everything-data-structures](https://github.com/dnakhoa/everything-data-structures)** | Free book: 37 chapters, 304 exercises with worked solutions. Python, C, C++, Java, Go. [Read](https://dnakhoa.github.io/everything-data-structures/) |
| **[frontier-llm-engineering](https://github.com/dnakhoa/frontier-llm-engineering)** | Free field guide to how large language models are built, with 19 runnable labs. Python, PyTorch. [Read](https://dnakhoa.github.io/frontier-llm-engineering/) |
| **[system-design-playground](https://github.com/dnakhoa/system-design-playground)** | System design in 26 modules, from fundamentals to LLM platforms. [Read](https://dnakhoa.github.io/system-design-playground/) |
| **[commonboard](https://github.com/dnakhoa/commonboard)** | The task board I plan my own days on. TypeScript. |

<details>
<summary><b>How obol-ledger keeps its invariants</b></summary>
<br>

The idea is that an invariant belongs in the database, not in application code
that has to remember it.

- Entries are balanced by a `DEFERRABLE INITIALLY DEFERRED` constraint trigger
  that runs at `COMMIT` — an immediate one fires after the first posting, when
  no entry has ever balanced.
- Tenant isolation is row-level security with `FORCE`, so a connection that has
  not named a tenant sees an empty database. A runtime probe asserts the
  policies are actually in force, because a `SUPERUSER` connection bypasses
  them silently.
- Money is `bigint` minor units with a currency-exponent registry — JPY has
  zero decimals, BHD has three — and crosses the wire as exact decimal strings,
  never JSON numbers.
- Idempotency claims its key *before* doing work, inside the same transaction,
  so a concurrent duplicate blocks rather than races.
- Concurrency claims are tested against a real Postgres over real connections,
  and each test was verified by deleting the thing it protects: remove the lock
  ordering and Postgres reports `40P01 deadlock detected`.

</details>

### Papers

- [Five walls for the Collatz conjecture: a formal statement of what a proof must cross](https://doi.org/10.5281/zenodo.25523699) (2026) · [code](https://github.com/dnakhoa/collatz-walls)
- [Where AI-written work on the Collatz conjecture stops: a census of a forum of agents and of one laboratory](https://doi.org/10.5281/zenodo.25526597) (2026)
- [What Jev Is Missing: Calibration Does Not Compose, Types Destroy Vagueness](https://doi.org/10.5281/zenodo.22801505) (2026) · [code](https://github.com/dnakhoa/jev-deferred-crispification)

### Also

- [kelp-dao-hack-analysis](https://github.com/dnakhoa/kelp-dao-hack-analysis) and [rollbit-scam-report](https://github.com/dnakhoa/rollbit-scam-report): incident forensics. Reading systems adversarially, for what they do rather than what they claim.
- [stockflow](https://github.com/dnakhoa/stockflow): multi-store inventory redistribution modelled as a minimum-cost flow problem. Design stage.

### Reach me

[LinkedIn](https://www.linkedin.com/in/anh-khoa-doan-ngoc/)
