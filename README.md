<picture><source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg"><img src="assets/hero-light.svg" width="100%" alt="Anh Khoa Doan Ngoc. Animation of one day on a power grid: parked electric cars charge overnight, when demand is low, and feed power back during the evening peak, so total demand stays nearly flat."></picture>

I'm most interested in the part of a system where correctness is provable — invariants, concurrency, data integrity — and in
putting the rules somewhere they cannot be bypassed rather than somewhere they
are merely followed.

PhD candidate at Auckland University of Technology (AUT), supervised by
Prof. Peter Chong, working on optimal charging and discharging for
vehicle-to-grid (V2G) electric-vehicle networks.

Previously: Master of IT, La Trobe University, Melbourne.

<sub>The picture above is that problem in miniature: ten cars, one day. The demand curve is illustrative; the charging schedule is a [real solution](tools/schedule.py) for it.</sub>

### Selected work

<p align="center">
<a href="https://github.com/dnakhoa/obol-ledger"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/obol-dark.svg"><img src="assets/obol-light.svg" width="410" alt="obol-ledger: a ledger whose rules are enforced by Postgres. An entry of 50.00 against 49.99 is refused at commit; 50.00 against 50.00 is posted."></picture></a>
<a href="https://github.com/dnakhoa/agent-to-production"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/agent-dark.svg"><img src="assets/agent-light.svg" width="410" alt="agent-to-production: a course that grades your agent on what it did. Three agents say they refunded $100; only the one whose refund exists exactly once passes."></picture></a>
<a href="https://github.com/dnakhoa/everything-data-structures"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/structures-dark.svg"><img src="assets/structures-light.svg" width="410" alt="everything-data-structures: a free book, 37 chapters, 304 exercises with solutions. A search hops through a three-layer vector index to the nearest point."></picture></a>
<a href="https://github.com/dnakhoa/frontier-llm-engineering"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/frontier-dark.svg"><img src="assets/frontier-light.svg" width="410" alt="frontier-llm-engineering: a free field guide, 26 chapters and 19 CPU labs. Paid only for right answers, a model reaches 0.996 accuracy; with a small bonus per thinking token it ends at 0.000."></picture></a>
<a href="https://github.com/dnakhoa/system-design-playground"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/playground-dark.svg"><img src="assets/playground-light.svg" width="410" alt="system-design-playground: system design in 26 modules, up to LLM platforms. One node leaves a hash ring and only its own keys move."></picture></a>
<a href="https://github.com/dnakhoa/collatz-walls"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/collatz-dark.svg"><img src="assets/collatz-light.svg" width="410" alt="collatz-walls: five limits that any proof of the Collatz conjecture must pass. The path of 27 climbs to 9,232 and reaches 1 after 111 steps."></picture></a>
</p>

Read online: [Everything Data Structures](https://dnakhoa.github.io/everything-data-structures/) · [Frontier LLM Engineering](https://dnakhoa.github.io/frontier-llm-engineering/) · [System Design](https://dnakhoa.github.io/system-design-playground/). Teaching material: writing something down is how I find out whether I actually understand it.

<details>
<summary><b>How obol-ledger keeps its invariants</b> (<a href="https://obol-ledger.vercel.app">live demo</a>, <a href="https://obol-ledger.vercel.app/break">try to break it</a>)</summary>
<br>

A double-entry accounting ledger built around the idea that an invariant
belongs in the database, not in application code that has to remember it.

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

- *Five walls for the Collatz conjecture: a formal statement of what a proof must cross.* [doi:10.5281/zenodo.25523699](https://doi.org/10.5281/zenodo.25523699)
- *Where AI-written work on the Collatz conjecture stops: a census of a forum of agents and of one laboratory.* [doi:10.5281/zenodo.25526597](https://doi.org/10.5281/zenodo.25526597)
- *What Jev Is Missing: Calibration Does Not Compose, Types Destroy Vagueness.* [doi:10.5281/zenodo.22801505](https://doi.org/10.5281/zenodo.22801505) · [code](https://github.com/dnakhoa/jev-deferred-crispification)

### Also

- **[commonboard](https://github.com/dnakhoa/commonboard)**: the task board I plan my own days on.
- **[stockflow](https://github.com/dnakhoa/stockflow)**: multi-store inventory redistribution modelled as a minimum-cost flow problem. Design stage.
- **[kelp-dao-hack-analysis](https://github.com/dnakhoa/kelp-dao-hack-analysis)** and **[rollbit-scam-report](https://github.com/dnakhoa/rollbit-scam-report)**: incident forensics. Reading systems adversarially, for what they do rather than what they claim.

### Reach me

[LinkedIn](https://www.linkedin.com/in/anh-khoa-doan-ngoc/)
